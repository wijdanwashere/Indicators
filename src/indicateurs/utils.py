import numpy as np
import pandas as pd


def aggregate_daily_data(data):
    """ Agrège les données par jour """
    data['datetime'] = pd.to_datetime(data['datetime'])

    data['date'] = data['datetime'].dt.date

    aggregated = (
        data.groupby('date')
        .agg({
            'stock_id': 'first',
            'id': lambda x: np.random.choice(x),
            'open': 'mean',
            'high': 'mean',
            'low': 'mean',
            'close': 'mean',
            'volume': 'mean',
            'dividends': 'mean',
            'stock_splits': 'mean'
        })
        .reset_index()
    )

    aggregated.rename(columns={'date': 'datetime'}, inplace=True)
    aggregated = aggregated.sort_values(by='datetime')

    return aggregated