import torch
import torch.nn as nn
import pandas as pd
import numpy as np
from forecasting.base import BaseForecaster
from loguru import logger
from sklearn.preprocessing import MinMaxScaler

class LSTMNetwork(nn.Module):
    def __init__(self, input_size, hidden_size, num_layers, output_size):
        super(LSTMNetwork, self).__init__()
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True)
        self.fc = nn.Linear(hidden_size, output_size)

    def forward(self, x):
        h0 = torch.zeros(self.num_layers, x.size(0), self.hidden_size).to(x.device)
        c0 = torch.zeros(self.num_layers, x.size(0), self.hidden_size).to(x.device)
        out, _ = self.lstm(x, (h0, c0))
        out = self.fc(out[:, -1, :])
        return out

class LSTMForecaster(BaseForecaster):
    def __init__(self, input_size=1, hidden_size=50, num_layers=2, output_size=1, sequence_length=10):
        super().__init__(model_name="LSTM")
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = LSTMNetwork(input_size, hidden_size, num_layers, output_size).to(self.device)
        self.sequence_length = sequence_length
        self.scaler = MinMaxScaler()
        self.criterion = nn.MSELoss()
        self.optimizer = torch.optim.Adam(self.model.parameters(), lr=0.01)

    def _create_sequences(self, data):
        xs, ys = [], []
        for i in range(len(data) - self.sequence_length):
            x = data[i:(i + self.sequence_length)]
            y = data[i + self.sequence_length]
            xs.append(x)
            ys.append(y)
        return np.array(xs), np.array(ys)

    def train(self, df: pd.DataFrame, target_col: str, epochs=20):
        logger.info(f"Training {self.model_name} model on {self.device}...")
        
        # Scale data
        data = df[target_col].values.reshape(-1, 1)
        scaled_data = self.scaler.fit_transform(data)
        
        X, y = self._create_sequences(scaled_data)
        X = torch.from_numpy(X).float().to(self.device)
        y = torch.from_numpy(y).float().to(self.device)
        
        self.model.train()
        for epoch in range(epochs):
            self.optimizer.zero_grad()
            outputs = self.model(X)
            loss = self.criterion(outputs, y)
            loss.backward()
            self.optimizer.step()
            
            if (epoch+1) % 5 == 0:
                logger.info(f"Epoch [{epoch+1}/{epochs}], Loss: {loss.item():.6f}")
                
        logger.info(f"{self.model_name} training complete.")

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        self.model.eval()
        # For simplicity, we use the first column if it's a series or assume 'Close'
        data = df.values.reshape(-1, 1)
        scaled_data = self.scaler.transform(data)
        
        X, _ = self._create_sequences(scaled_data)
        X = torch.from_numpy(X).float().to(self.device)
        
        with torch.no_grad():
            outputs = self.model(X)
            predictions = self.scaler.inverse_transform(outputs.cpu().numpy())
            
        # Pad with zeros to match original length for comparison
        full_preds = np.zeros(len(df))
        full_preds[self.sequence_length:] = predictions.flatten()
        return full_preds
