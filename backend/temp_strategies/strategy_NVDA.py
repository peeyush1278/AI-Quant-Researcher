import pandas as pd
import numpy as np
import ta
from backtesting.engine import BaseStrategy

class AIGeneratedStrategy(BaseStrategy):
    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        rsi = ta.momentum.RSIIndicator(df['Close'], window=14).rsi()
        macd = ta.trend.MACD(df['Close'], window_slow=26, window_fast=12, window_sign=9).macd()
        macd_signal = ta.trend.MACD(df['Close'], window_slow=26, window_fast=12, window_sign=9).macd_signal()
        
        buy_signals = (rsi < 70) & (macd < macd_signal)
        sell_signals = (rsi > 75) & (macd > macd_signal)
        
        signals = pd.Series(0, index=df.index)
        signals[buy_signals] = 1
        signals[sell_signals] = -1
        
        return signals