from prophet import Prophet
import pandas as pd
import numpy as np
from forecasting.base import BaseForecaster
from loguru import logger

class ProphetForecaster(BaseForecaster):
    def __init__(self):
        super().__init__(model_name="Prophet")
        self.model = Prophet(
            daily_seasonality=True,
            yearly_seasonality=True,
            weekly_seasonality=True
        )

    def train(self, df: pd.DataFrame, target_col: str):
        """
        Prophet expects 'ds' (datestamp) and 'y' (target) columns.
        """
        logger.info(f"Training {self.model_name} model...")
        
        # Prepare data for Prophet
        prophet_df = df.reset_index()[['Date', 'Close']].rename(columns={'Date': 'ds', 'Close': 'y'})
        
        # Date needs to be timezone-naive for Prophet
        if prophet_df['ds'].dt.tz is not None:
            prophet_df['ds'] = prophet_df['ds'].dt.tz_localize(None)
            
        self.model.fit(prophet_df)
        logger.info(f"{self.model_name} training complete.")

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """
        Prophet prediction usually generates its own future dates, 
        but we can use it to predict for existing dates too.
        """
        # Prepare input
        future_df = df.reset_index()[['Date']].rename(columns={'Date': 'ds'})
        if future_df['ds'].dt.tz is not None:
            future_df['ds'] = future_df['ds'].dt.tz_localize(None)
            
        forecast = self.model.predict(future_df)
        return forecast['yhat'].values
