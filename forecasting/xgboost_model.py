import xgboost as xgb
import pandas as pd
import numpy as np
from forecasting.base import BaseForecaster
from loguru import logger

class XGBoostForecaster(BaseForecaster):
    def __init__(self, params=None):
        super().__init__(model_name="XGBoost")
        self.params = params or {
            'objective': 'reg:squarederror',
            'n_estimators': 100,
            'learning_rate': 0.1,
            'max_depth': 5,
            'n_jobs': -1  # Use all CPU cores
        }
        self.model = xgb.XGBRegressor(**self.params)

    def train(self, df: pd.DataFrame, target_col: str):
        logger.info(f"Training {self.model_name} model...")
        
        # Split features and target
        X = df.drop(columns=[target_col])
        y = df[target_col]
        
        # Basic split for demonstration (last 20% for validation)
        split_idx = int(len(df) * 0.8)
        X_train, X_val = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_val = y.iloc[:split_idx], y.iloc[split_idx:]
        
        self.model.fit(
            X_train, y_train,
            eval_set=[(X_val, y_val)],
            verbose=False
        )
        logger.info(f"{self.model_name} training complete.")

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        return self.model.predict(df)
