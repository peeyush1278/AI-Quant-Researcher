import pandas as pd
import numpy as np
from loguru import logger
from abc import ABC, abstractmethod

class BaseStrategy(ABC):
    """
    Base class for all AI-generated strategies.
    The agent must implement the generate_signals method.
    """
    @abstractmethod
    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        """
        Input: DataFrame with Close, High, Low, Open, Volume
        Output: Series of signals (1, -1, 0)
        """
        pass

class BacktestEngine:

    def __init__(self, initial_capital: float = 100000.0, commission: float = 0.001, slippage: float = 0.0005):
        self.initial_capital = initial_capital
        self.commission = commission
        self.slippage = slippage

    def run(self, df: pd.DataFrame, signals: pd.Series) -> pd.DataFrame:
        """
        Run the vectorized backtest.
        signals: 1 (long), -1 (short), 0 (flat)
        """
        logger.info("Running vectorized backtest...")
        
        results = df.copy()
        results['signal'] = signals
        
        # Shift signals to avoid look-ahead bias (we trade on the close of the day the signal was generated, 
        # so we get the return of the NEXT day)
        results['position'] = results['signal'].shift(1).fillna(0)
        
        # Calculate daily returns
        results['market_returns'] = results['Close'].pct_change()
        
        # Strategy returns (before costs)
        results['strategy_returns_raw'] = results['position'] * results['market_returns']
        
        # Apply transaction costs (only when position changes)
        results['trades'] = results['position'].diff().abs().fillna(0)
        results['costs'] = results['trades'] * (self.commission + self.slippage)
        
        results['strategy_returns'] = results['strategy_returns_raw'] - results['costs']
        results['strategy_returns'] = results['strategy_returns'].fillna(0)
        
        # Calculate equity curve
        results['cumulative_returns'] = (1 + results['strategy_returns']).cumprod()
        results['equity_curve'] = results['cumulative_returns'] * self.initial_capital
        
        logger.info(f"Backtest complete. Final Equity: {results['equity_curve'].iloc[-1]:.2f}")
        return results
