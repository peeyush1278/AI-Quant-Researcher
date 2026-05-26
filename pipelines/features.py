import pandas as pd
import numpy as np
from ta.trend import SMAIndicator, EMAIndicator, MACD
from ta.momentum import RSIIndicator, StochasticOscillator
from ta.volatility import BollingerBands
from loguru import logger

class FeatureEngineer:
    def __init__(self):
        pass

    def add_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Add a set of common technical indicators to the dataframe.
        """
        logger.info("Adding technical indicators...")
        
        # Ensure column names are lowercase for consistency with 'ta' library if needed,
        # but yfinance usually provides 'Open', 'High', 'Low', 'Close', 'Volume'
        
        # 1. Trend Indicators
        df['sma_20'] = SMAIndicator(close=df['Close'], window=20).sma_indicator()
        df['sma_50'] = SMAIndicator(close=df['Close'], window=50).sma_indicator()
        df['ema_20'] = EMAIndicator(close=df['Close'], window=20).ema_indicator()
        
        macd = MACD(close=df['Close'])
        df['macd'] = macd.macd()
        df['macd_signal'] = macd.macd_signal()
        df['macd_diff'] = macd.macd_diff()

        # 2. Momentum Indicators
        df['rsi'] = RSIIndicator(close=df['Close']).rsi()
        
        stoch = StochasticOscillator(high=df['High'], low=df['Low'], close=df['Close'])
        df['stoch_k'] = stoch.stoch()
        df['stoch_d'] = stoch.stoch_signal()

        # 3. Volatility Indicators
        bb = BollingerBands(close=df['Close'])
        df['bb_high'] = bb.bollinger_hband()
        df['bb_low'] = bb.bollinger_lband()
        df['bb_mid'] = bb.bollinger_mavg()

        # 4. Returns & Target
        df['returns'] = df['Close'].pct_change()
        df['target'] = df['returns'].shift(-1)  # Predict next day's returns
        
        # Drop rows with NaN values created by indicators/target
        df = df.dropna()
        
        logger.info(f"Feature engineering complete. Total features: {len(df.columns)}")
        return df

if __name__ == "__main__":
    # Test feature engineering
    import os
    
    data_path = "./data/AAPL_1d.parquet"
    if os.path.exists(data_path):
        df = pd.read_parquet(data_path)
        fe = FeatureEngineer()
        featured_df = fe.add_technical_indicators(df)
        print(featured_df.tail())
    else:
        print(f"Data not found at {data_path}. Run ingestion first.")
