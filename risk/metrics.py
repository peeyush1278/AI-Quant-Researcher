import numpy as np
import pandas as pd

class RiskMetrics:
    @staticmethod
    def calculate_sharpe_ratio(returns: pd.Series, risk_free_rate: float = 0.0, periods_per_year: int = 252) -> float:
        """
        Calculate the annualized Sharpe Ratio.
        """
        excess_returns = returns - (risk_free_rate / periods_per_year)
        if excess_returns.std() == 0:
            return 0.0
        return np.sqrt(periods_per_year) * excess_returns.mean() / excess_returns.std()

    @staticmethod
    def calculate_sortino_ratio(returns: pd.Series, risk_free_rate: float = 0.0, periods_per_year: int = 252) -> float:
        """
        Calculate the annualized Sortino Ratio (only considers downside volatility).
        """
        excess_returns = returns - (risk_free_rate / periods_per_year)
        downside_returns = excess_returns[excess_returns < 0]
        if len(downside_returns) == 0 or downside_returns.std() == 0:
            return 0.0
        return np.sqrt(periods_per_year) * excess_returns.mean() / downside_returns.std()

    @staticmethod
    def calculate_max_drawdown(equity_curve: pd.Series) -> float:
        """
        Calculate the Maximum Drawdown from an equity curve.
        """
        running_max = equity_curve.cummax()
        drawdown = (equity_curve - running_max) / running_max
        return drawdown.min()

    @staticmethod
    def calculate_var(returns: pd.Series, confidence_level: float = 0.95) -> float:
        """
        Calculate the Value at Risk (VaR) using the historical method.
        """
        return np.percentile(returns, (1 - confidence_level) * 100)

    @staticmethod
    def get_summary_report(returns: pd.Series, equity_curve: pd.Series) -> dict:
        """
        Generate a full risk report.
        """
        total_return = (equity_curve.iloc[-1] / equity_curve.iloc[0]) - 1
        sharpe = RiskMetrics.calculate_sharpe_ratio(returns)
        sortino = RiskMetrics.calculate_sortino_ratio(returns)
        max_dd = RiskMetrics.calculate_max_drawdown(equity_curve)
        var_95 = RiskMetrics.calculate_var(returns, 0.95)
        
        # Annualized volatility
        volatility = returns.std() * np.sqrt(252)
        
        return {
            "total_return": total_return,
            "annualized_volatility": volatility,
            "sharpe_ratio": sharpe,
            "sortino_ratio": sortino,
            "max_drawdown": max_dd,
            "var_95": var_95
        }
