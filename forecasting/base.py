from abc import ABC, abstractmethod
import pandas as pd
import numpy as np

class BaseForecaster(ABC):
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.model = None

    @abstractmethod
    def train(self, df: pd.DataFrame, target_col: str):
        """
        Train the model on the provided dataframe.
        """
        pass

    @abstractmethod
    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """
        Generate predictions for the provided dataframe.
        """
        pass

    def evaluate(self, y_true: np.ndarray, y_pred: np.ndarray):
        """
        Calculate common regression metrics.
        """
        from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
        
        mse = mean_squared_error(y_true, y_pred)
        rmse = np.sqrt(mse)
        mae = mean_absolute_error(y_true, y_pred)
        r2 = r2_score(y_true, y_pred)
        
        return {
            "mse": mse,
            "rmse": rmse,
            "mae": mae,
            "r2": r2
        }
