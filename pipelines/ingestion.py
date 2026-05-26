import yfinance as yf
import pandas as pd
import os
from loguru import logger
from datetime import datetime, timedelta

class DataIngestor:
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = data_dir
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

    async def fetch_historical_data(self, ticker: str, period: str = "5y", interval: str = "1d"):
        """
        Fetch historical data for a ticker using yfinance.
        """
        logger.info(f"Fetching historical data for {ticker} (period={period}, interval={interval})")
        
        try:
            stock = yf.Ticker(ticker)
            df = stock.history(period=period, interval=interval)
            
            if df.empty:
                logger.warning(f"No data found for {ticker}")
                return None
            
            # Save to parquet
            file_path = os.path.join(self.data_dir, f"{ticker}_{interval}.parquet")
            df.to_parquet(file_path)
            
            logger.info(f"Successfully saved {len(df)} rows for {ticker} to {file_path}")
            return file_path
            
        except Exception as e:
            logger.error(f"Error fetching data for {ticker}: {str(e)}")
            return None

    def get_local_data(self, ticker: str, interval: str = "1d"):
        """
        Load locally stored data.
        """
        file_path = os.path.join(self.data_dir, f"{ticker}_{interval}.parquet")
        if os.path.exists(file_path):
            return pd.read_parquet(file_path)
        return None

if __name__ == "__main__":
    # Test ingestion
    import asyncio
    
    async def test():
        ingestor = DataIngestor()
        await ingestor.fetch_historical_data("AAPL")
        await ingestor.fetch_historical_data("BTC-USD")
        
    asyncio.run(test())
