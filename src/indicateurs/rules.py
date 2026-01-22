import datetime
import pandas as pd
import pytz

class Scorer_rule:
    """Classe abstraite pour les règles de calcul des indicateurs"""

    @staticmethod
    def calculate_TR(data):
        """Calcul du True Range, méthode statique"""
        if isinstance(data, pd.DataFrame):  
            data['high-low'] = data['high'] - data['low']
            data['high-close'] = abs(data['high'] - data['close'].shift(1))
            data['low-close'] = abs(data['low'] - data['close'].shift(1))
            data['True_range'] = data[['high-low', 'high-close', 'low-close']].max(axis=1)
            return data['True_range']
        else:
            raise TypeError("The data parameter must be a pandas DataFrame.")

    @staticmethod
    def validate_data(data):
        required_columns = ['open', 'high', 'low', 'close']

        if not isinstance(data, pd.DataFrame):
            raise TypeError("The data parameter must be a pandas DataFrame.")
        missing_columns = [col for col in required_columns if col not in data.columns]
        if missing_columns:
            raise ValueError(f"Missing required columns: {missing_columns}")


class Scorer_rule_tendance(Scorer_rule):

    @staticmethod
    def calculate_adx(data, period=14):
        """Calcul du ADX, méthode statique"""

        data['True_range'] = Scorer_rule.calculate_TR(data)

        # Calculer direction_mouvement_haut et direction_mouvement_bas
        data['direction_mouvement_haut'] = data['high'].diff()
        data['direction_mouvement_bas'] = -data['low'].diff()
        data['direction_mouvement_haut'] = data.apply(lambda row: row['direction_mouvement_haut'] if row['direction_mouvement_haut'] > row['direction_mouvement_bas'] and row['direction_mouvement_haut'] > 0 else 0, axis=1)
        data['direction_mouvement_bas'] = data.apply(lambda row: row['direction_mouvement_bas'] if row['direction_mouvement_bas'] > row['direction_mouvement_haut'] and row['direction_mouvement_bas'] > 0 else 0, axis=1)

        # Lisser True_range, direction_mouvement_haut et direction_mouvement_bas
        data['True_range_smooth'] = data['True_range'].rolling(window=period).mean()
        data['direction_mouvement_haut_smooth'] = data['direction_mouvement_haut'].rolling(window=period).mean()
        data['direction_mouvement_bas_smooth'] = data['direction_mouvement_bas'].rolling(window=period).mean()

        # Calculer les indices directionnels (+DI, indice_direct_basse)
        data['indice_direct_haute'] = (data['direction_mouvement_haut_smooth'] / data['True_range_smooth']) * 100
        data['indice_direct_basse'] = (data['direction_mouvement_bas_smooth'] / data['True_range_smooth']) * 100

        # Calculer DX
        data['indice_direct'] = (abs(data['indice_direct_haute'] - data['indice_direct_basse']) / (data['indice_direct_haute'] + data['indice_direct_basse'])) * 100

        # Calculer ADX
        data['indice_direct_moyen'] = data['indice_direct'].rolling(window=period).mean()
        data[['indice_direct_moyen']] = data[['indice_direct_moyen']]

        data.drop(['direction_mouvement_haut', 
                   'direction_mouvement_bas', 
                   'True_range',
                   'True_range_smooth', 
                   'direction_mouvement_haut_smooth', 
                   'direction_mouvement_bas_smooth', 
                   'indice_direct_haute', 
                   'indice_direct_basse', 
                   'indice_direct'
                   ], axis=1, inplace=True)
        return data.iloc[-1][['indice_direct_moyen']]

    @staticmethod
    def calculate_supertrend(data, period=14, multiplier=3):
        """
        Calcul du Supertrend : indicateur de tendance
        Il repose sur la moyenne des prix et le concept de la volatilité mesurée par l'ATR (Average True Range).
        """

        data['True_range'] = Scorer_rule.calculate_TR(data)

        # Calcul de l'ATR
        data['ATR'] = data['True_range'].rolling(window=period).mean()

        # Calcul des bandes
        data['Median Price'] = (data['high'] + data['low']) / 2
        data['Upper Band'] = data['Median Price'] + (multiplier * data['ATR'])
        data['Lower Band'] = data['Median Price'] - (multiplier * data['ATR'])

        # Initialisation des colonnes
        data['Supertrend'] = data['close']
        data['Trend'] = True  # True pour tendance haussière, False pour baissière

        # Calcul du Supertrend
        for i in range(1, len(data)):
            if data.loc[i, 'close'] > data.loc[i-1, 'Upper Band']:
                data.loc[i, 'Supertrend'] = data.loc[i, 'Lower Band']
                data.loc[i, 'Trend'] = True
            elif data.loc[i, 'close'] < data.loc[i-1, 'Lower Band']:
                data.loc[i, 'Supertrend'] = data.loc[i, 'Upper Band']
                data.loc[i, 'Trend'] = False
            else:
                data.loc[i, 'Supertrend'] = data.loc[i-1, 'Supertrend']
                data.loc[i, 'Trend'] = data.loc[i-1, 'Trend']

        data.drop(['True_range', 
                   'ATR', 
                   'Median Price', 
                   'Upper Band', 
                   'Lower Band'
                   ], axis=1, inplace=True)
        return data.iloc[-1][['Supertrend', 'Trend']]

    @staticmethod
    def ichimoku_kinko_hyo(data, period1=9, period2=26, period3=52):
        """ Calcul de l'indicateur Ichimoku Kinko Hyo. """

        # Calcul de la Tenkan-sen (Ligne de conversion)
        data['Tenkan-sen'] = (data['high'].rolling(window=period1).max() + data['low'].rolling(window=period1).min()) / 2

        # Calcul de la Kijun-sen (Ligne de base)
        data['Kijun-sen'] = (data['high'].rolling(window=period2).max() + data['low'].rolling(window=period2).min()) / 2

        # Calcul de la Senkou Span A
        data['Senkou Span A'] = (data['Tenkan-sen'] + data['Kijun-sen']) / 2

        # Calcul de la Senkou Span B
        data['Senkou Span B'] = (data['high'].rolling(window=period3).max() + data['low'].rolling(window=period3).min()) / 2

        # Calcul de la Chikou Span
        data['Chikou Span'] = data['close'].shift(-period2) # Décalage de 26 périodes

        data["bullish_30d"] = data["Tenkan-sen"] > data["Kijun-sen"]
        data["bullish_60d"] = data["Senkou Span A"] > data["Senkou Span B"]
        data["bullish_OK"] = data['Chikou Span'] > data['close']

        data.drop(['Tenkan-sen', 
                   'Kijun-sen', 
                   'Chikou Span'
                   ], axis=1, inplace=True)
        return data.iloc[-1][['bullish_30d', 'Senkou Span A', 'Senkou Span B', 'bullish_60d', 'bullish_OK']]


    def get_scorer_with_tendance_rules(self, info_table):
        """Applique les règles et renvoie la réponse du score"""
        Scorer_rule.validate_data(info_table)

        ret = {}
        ret["ADX"]  = self.calculate_adx(info_table)
        ret["Supertrend"] = self.calculate_supertrend(info_table)
        ret['Ichimoku_Kinko_Hyo'] = self.ichimoku_kinko_hyo(info_table)

        return ret


class Scorer_rule_oscillateurs(Scorer_rule):

    @staticmethod
    def calculate_rsi(data, period=14):
        """Calcul de l'indicateur RSI (Relative Strength Index)"""

        delta = data['close'].diff()
        gain = (delta.where(delta > 0, 0))
        loss = (-delta.where(delta < 0, 0))

        avg_gain = gain.rolling(window=period, min_periods=5).mean()
        avg_loss = loss.rolling(window=period, min_periods=5).mean()

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        data['RSI'] = rsi * 2 - 100

        return data.iloc[-1][['RSI']]

    @staticmethod
    def calculate_macd(data, short_period=12, long_period=26, signal_period=9):
        """ Calculer MACD, Signal et Histogramme """

        # Calcul des EMA
        data['EMA_short'] = data['close'].ewm(span=short_period, adjust=False).mean()
        data['EMA_long'] = data['close'].ewm(span=long_period, adjust=False).mean()

        data['MACD'] = data['EMA_short'] - data['EMA_long']
        data['Signal'] = data['MACD'].ewm(span=signal_period, adjust=False).mean()

        data['Tendance_MACD'] = data['MACD'] > data['Signal']

        data['Histogram'] = data['MACD'] - data['Signal']

        data.drop(['EMA_short', 
                   'EMA_long', 
                   'Signal'
                   ], axis=1, inplace=True)
        return data.iloc[-1][['Tendance_MACD', 'Histogram']]

    def get_scorer_with_oscillateurs_rules(self, info_table):
        """Applique les règles et renvoie la réponse du score"""
        Scorer_rule.validate_data(info_table)

        ret = {}
        ret["RSI"] = self.calculate_rsi(info_table)
        ret["MACD"] = self.calculate_macd(info_table)

        return ret
