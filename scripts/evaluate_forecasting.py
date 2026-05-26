import pandas as pd
import numpy as np
import os
import sys
from loguru import logger

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipelines.features import FeatureEngineer
from forecasting.xgboost_model import XGBoostForecaster
from forecasting.prophet_model import ProphetForecaster
from forecasting.lstm_model import LSTMForecaster

async def run_evaluation(ticker="AAPL"):
    logger.info(f"Starting forecasting evaluation for {ticker}...")
    
    # 1. Load Data
    data_path = f"./data/{ticker}_1d.parquet"
    if not os.path.exists(data_path):
        logger.error(f"Data not found for {ticker}. Please run ingestion first.")
        return

    df = pd.read_parquet(data_path)
    
    # 2. Feature Engineering
    fe = FeatureEngineer()
    df_featured = fe.add_technical_indicators(df)
    
    # 3. XGBoost Evaluation
    xgb_model = XGBoostForecaster()
    xgb_model.train(df_featured, target_col="target")
    
    # Simple evaluation on the same data for demo
    X = df_featured.drop(columns=["target"])
    y_true = df_featured["target"].values
    y_pred_xgb = xgb_model.predict(X)
    
    metrics_xgb = xgb_model.evaluate(y_true, y_pred_xgb)
    logger.info(f"XGBoost Metrics: {metrics_xgb}")

    # 4. Prophet Evaluation
    # prophet_model = ProphetForecaster()
    # prophet_model.train(df, target_col="Close") # Prophet uses raw prices usually
    # y_pred_prophet = prophet_model.predict(df)
    
    # For metric comparison, we'd need to align targets, but skipping for brevity
    # logger.info("Prophet prediction complete.")

    # 5. LSTM Evaluation
    lstm_model = LSTMForecaster()
    lstm_model.train(df, target_col="Close")
    y_pred_lstm = lstm_model.predict(df[["Close"]])
    
    # Evaluate LSTM (skipping first sequence_length rows)
    y_true_lstm = df["Close"].values[lstm_model.sequence_length:]
    y_pred_lstm_valid = y_pred_lstm[lstm_model.sequence_length:]
    metrics_lstm = lstm_model.evaluate(y_true_lstm, y_pred_lstm_valid)
    logger.info(f"LSTM Metrics: {metrics_lstm}")

    logger.info("Evaluation complete.")

if __name__ == "__main__":
    import asyncio
    asyncio.run(run_evaluation("AAPL"))
