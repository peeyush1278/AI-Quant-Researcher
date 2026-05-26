import numpy as np
import pandas as pd
from scipy.optimize import minimize
from loguru import logger
from typing import List, Dict

class PortfolioOptimizer:
    """
    Implements Modern Portfolio Theory (MPT) for optimal capital allocation.
    """
    def __init__(self, risk_free_rate: float = 0.02):
        self.risk_free_rate = risk_free_rate

    def calculate_optimal_weights(self, returns: pd.DataFrame) -> Dict[str, float]:
        """
        Finds the weights that maximize the Sharpe Ratio.
        """
        if returns.empty or len(returns.columns) < 2:
            logger.warning("Insufficient data for portfolio optimization. Using equal weights.")
            return {col: 1.0/len(returns.columns) for col in returns.columns} if not returns.empty else {}

        num_assets = len(returns.columns)
        args = (returns.mean(), returns.cov(), self.risk_free_rate)
        constraints = ({'type': 'eq', 'fun': lambda x: np.sum(x) - 1})
        bounds = tuple((0, 1) for _ in range(num_assets))
        initial_guess = num_assets * [1. / num_assets]

        logger.info("Optimizing portfolio weights (Max Sharpe Ratio)...")
        try:
            result = minimize(
                self._negative_sharpe,
                initial_guess,
                args=args,
                method='SLSQP',
                bounds=bounds,
                constraints=constraints
            )
            
            if not result.success:
                raise ValueError("Optimization failed")
                
            weights = result.x
            return {returns.columns[i]: round(weights[i], 4) for i in range(num_assets)}
            
        except Exception as e:
            logger.error(f"Portfolio optimization error: {e}")
            return {col: 1.0/num_assets for col in returns.columns}

    def _negative_sharpe(self, weights, avg_returns, cov_matrix, rf_rate):
        """
        Objective function to minimize (negative Sharpe).
        """
        p_ret = np.sum(avg_returns * weights) * 252
        p_vol = np.sqrt(np.dot(weights.T, np.dot(cov_matrix * 252, weights)))
        return -(p_ret - rf_rate) / p_vol

if __name__ == "__main__":
    # Quick test
    data = pd.DataFrame({
        'AAPL': np.random.normal(0.001, 0.02, 100),
        'MSFT': np.random.normal(0.0012, 0.018, 100)
    })
    opt = PortfolioOptimizer()
    print(opt.calculate_optimal_weights(data))
