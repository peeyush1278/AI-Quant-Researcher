import importlib.util
import os
import sys
import pandas as pd
from loguru import logger
from backtesting.engine import BacktestEngine, BaseStrategy
from typing import Dict, Any

class StrategyExecutor:
    """
    Handles the execution of dynamically generated AI strategy code.
    """
    def __init__(self, temp_dir: str = "./temp_strategies"):
        self.temp_dir = temp_dir
        os.makedirs(self.temp_dir, exist_ok=True)
        self.engine = BacktestEngine()

    def run_strategy(self, ticker: str, code: str, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Saves, imports, and executes the AI-generated strategy code.
        """
        strategy_file = os.path.join(self.temp_dir, f"strategy_{ticker}.py")
        
        # 1. Save the code to a file
        with open(strategy_file, "w") as f:
            f.write(code)
        
        logger.info(f"Strategy code saved to {strategy_file}")

        try:
            # 2. Dynamic Import
            spec = importlib.util.spec_from_file_location("AIGeneratedStrategy", strategy_file)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            # 3. Instantiate and Generate Signals
            strategy_class = getattr(module, "AIGeneratedStrategy")
            strategy_obj = strategy_class()
            
            signals = strategy_obj.generate_signals(df)
            
            # 4. Run Backtest
            backtest_results = self.engine.run(df, signals)
            
            # 5. Extract Metrics
            metrics = {
                "final_equity": float(backtest_results['equity_curve'].iloc[-1]),
                "total_return": float(backtest_results['cumulative_returns'].iloc[-1] - 1),
                "sharpe": float(backtest_results['strategy_returns'].mean() / backtest_results['strategy_returns'].std() * (252**0.5)) if backtest_results['strategy_returns'].std() != 0 else 0
            }
            
            return {
                "status": "success",
                "metrics": metrics,
                "results_df": backtest_results
            }

        except Exception as e:
            logger.error(f"Failed to execute strategy for {ticker}: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
        finally:
            # Clean up sys.modules to allow reloading if needed
            if "AIGeneratedStrategy" in sys.modules:
                del sys.modules["AIGeneratedStrategy"]

if __name__ == "__main__":
    pass
