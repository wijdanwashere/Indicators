
import numpy as np
import pandas as pd
import logging
from score_all_ import Scorer
from config import DATABASE_URL, SCHEMA_NAME, TABLE_NAME
from sqlalchemy import create_engine, MetaData, Table, Column, BigInteger, String, TIMESTAMP, Float, Boolean, PrimaryKeyConstraint, insert, inspect, text

from src.indicateurs.utils import aggregate_daily_data

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def safe_extract(series, key, default=0):
    """
    Extrait une valeur d'une série ou retourne une valeur par défaut si la série est None ou si la clé n'existe pas.
    """
    if series is None or not isinstance(series, pd.Series):
        return default
    return series.get(key, default)

def create_rows(stock_name, data, results):
    """
    Crée une liste de lignes pour insertion dans la base de données avec les données traitées.
    """
    if data.empty:
        logger.info(f"Aucune donnée pour {stock_name}.")
        return []

    data = aggregate_daily_data(data)

    rows = []

    for i in range(len(data)):
        row = {
            **data.iloc[i].to_dict(),
            "adx": results.get("ADX", pd.DataFrame()).iloc[i]["indice_direct_moyen"] or 0,
            "supertrend": results.get("Supertrend", pd.DataFrame()).iloc[i]["Supertrend"] or 0,
            "trend": results.get("Supertrend", pd.DataFrame()).iloc[i]["Trend"] or 0,
            "ichimoku_senkou_a": results.get("Ichimoku_Kinko_Hyo", pd.DataFrame()).iloc[i]["Senkou Span A"] or 0,
            "ichimoku_senkou_b": results.get("Ichimoku_Kinko_Hyo", pd.DataFrame()).iloc[i]["Senkou Span B"] or 0,
            "bullish_30d": results.get("Ichimoku_Kinko_Hyo", pd.DataFrame()).iloc[i]["bullish_30d"] or 0,
            "bullish_60d": results.get("Ichimoku_Kinko_Hyo", pd.DataFrame()).iloc[i]["bullish_60d"] or 0,
            "bullish_ok": results.get("Ichimoku_Kinko_Hyo", pd.DataFrame()).iloc[i]["bullish_OK"] or 0,
            "rsi": results.get("RSI", pd.DataFrame()).iloc[i]["RSI"] or 0,
            "macd": results.get("MACD", pd.DataFrame()).iloc[i]["Tendance_MACD"] or 0,
            "macd_histogram": results.get("MACD", pd.DataFrame()).iloc[i]["Histogram"] or 0
        }

        # row.pop('datetime', None)
        # row.pop('stock_id', None)

        row_cleaned = {
            key: (
                value.item() if isinstance(value, np.generic) else
                value.isoformat() if isinstance(value, pd.Timestamp) else
                bool(value) if isinstance(value, (np.bool_, np.bool)) else
                value
            ) for key, value in row.items()
        }

        rows.append(row_cleaned)

    return rows


def create_table(engine, metadata):
    """
    Crée la table si elle n'existe pas déjà.
    """
    inspector = inspect(engine)
    tables_in_schema = inspector.get_table_names(schema=SCHEMA_NAME)

    TSAI_CRD_INDICATEUR_table = Table(
        TABLE_NAME,
        metadata,
        Column('stock_id', BigInteger, nullable=False, comment='Identifiant unique de la ligne dans stocks'),
        Column('datetime', TIMESTAMP, nullable=False, comment='Date et heure du get de yfinance'),
        Column('id', BigInteger, comment='Identifiant unique de la ligne dans price_history'),
        Column('dividends', Float, comment='Dividendes versés'),
        Column('stock_splits', Float, comment='Fractionnement des actions'),
        Column('open', Float, comment='Prix d\'ouverture du stock'),
        Column('high', Float, comment='Prix le plus haut atteint pendant la période'),
        Column('low', Float, comment='Prix le plus bas atteint pendant la période'),
        Column('close', Float, comment='Prix de clôture du stock'),
        Column('volume', BigInteger, comment='Volume des actions échangées'),
        Column('adx', Float, comment='0_20 : Marché sans tendance claire, ou faible tendance ; 20_40 : Tendance modérée ; 40_60 : Forte tendance ; 60_100 : Tendance très forte.'),
        Column('supertrend', Float, comment='Supertrend numeric value'),
        Column('trend', Boolean, comment='True si hausse , False si bas'),
        Column('ichimoku_senkou_a', Float, comment='moyenne 26 jours'),
        Column('ichimoku_senkou_b', Float, comment='moyenne 52 jours'),
        Column('bullish_30d', Boolean, comment='True si tendance haute sur 30 jours'),
        Column('bullish_60d', Boolean, comment='True si tendance haute sur 60 jours'),
        Column('bullish_ok', Boolean, comment='True si tendance haussière : CONFIRMATION DE 60 '),
        Column('rsi', Float, comment='-100 et 100 : 100 tendance haussière, -100 tendance baissière'),
        Column('macd', Boolean, comment='True si tendance haussière'),
        Column('macd_histogram', Float, comment='Histogramme MACD pour les graph'),
        PrimaryKeyConstraint('stock_id', 'datetime', name='pk_stock_datetime')
    )
    TSAI_CRD_INDICATEUR_table.comment = 'Table des Indicateurs.'
    
    if TABLE_NAME not in tables_in_schema:
        metadata.create_all(engine)
        logger.info(f"Table '{TABLE_NAME}' créée avec succès dans le schéma '{SCHEMA_NAME}'.")

    return TSAI_CRD_INDICATEUR_table

def fetch_data(conn):
    """
    Récupère les données nécessaires de la base de données.
    """
    query_all_data = """
    SELECT 
        s.name AS stock_name,
        ph.* 
    FROM 
        tsai_raw_price_history ph
    JOIN 
        tsai_raw_stocks s ON ph.stock_id =  s.id
    """
    try:
        return pd.read_sql_query(query_all_data, conn)
    except ValueError as e:
        logger.error(f"Erreur lors de la récupération des données: {e}")
        return pd.DataFrame()

def insert_data(conn, table, row):
    """
    Insère les données dans la table spécifiée.
    """
    try:
        query = insert(table).values(row)
        conn.execute(query)
        conn.commit()
    except Exception as e:
        logger.error(f"Erreur lors de l'insertion des données: {e}")

def main():
    engine = create_engine(DATABASE_URL)
    metadata = MetaData(schema=SCHEMA_NAME)
    with engine.connect() as conn:
        table = create_table(engine, metadata)
        conn.execute(text("""
            GRANT SELECT ON TABLE data_admin."TSAI_CRD_INDICATEUR" TO data_ro;
            """))
        all_data = fetch_data(conn)
        if not all_data.empty:
            grouped_data = all_data.groupby("stock_name")
            for stock_name, data in grouped_data:
                results = Scorer().score(data)
                # data.drop(['date'], axis=1, inplace=True)
                rows = create_rows(stock_name, data, results)
                for row in rows:
                    insert_data(conn, table, row)
        else:
            logger.warning("Aucune donnée à traiter.")

if __name__ == '__main__':
    main()
