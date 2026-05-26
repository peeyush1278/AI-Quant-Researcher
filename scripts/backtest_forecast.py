import os
import sys
import asyncio
import pandas as pd
from loguru import logger

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipelines.features import FeatureEngineer
from forecasting.xgboost_model import XGBoostForecaster
from backtesting.engine import BacktestEngine
from risk.metrics import RiskMetrics

async def run_strategy_backtest(ticker="AAPL"):
    """
    Executes a vectorized backtest by training an XGBoost return forecaster
    on engineering features and simulating the performance.
    """
    logger.info(f"Starting predictive strategy backtest for: {ticker}...")
    
    # 1. Load Data
    data_path = f"./data/{ticker}_1d.parquet"
    if not os.path.exists(data_path):
        logger.error(f"Parquet data not found for {ticker}. Please run yfinance ingestion first.")
        return

    df = pd.read_parquet(data_path)
    
    # 2. Feature Engineering
    fe = FeatureEngineer()
    df_featured = fe.add_technical_indicators(df)
    
    # 3. Train Forecasting Model (XGBoost)
    xgb_model = XGBoostForecaster()
    xgb_model.train(df_featured, target_col="target")
    
    # 4. Generate Signals
    # We use the forecasting model to predict next-day returns
    X = df_featured.drop(columns=["target"])
    predictions = xgb_model.predict(X)
    
    # Quantitative Rule: Long if predicted return > 0.1%, Short if < -0.1%
    signals = pd.Series(0, index=df_featured.index)
    signals[predictions > 0.001] = 1
    signals[predictions < -0.001] = -1
    
    # 5. Run Backtest
    engine = BacktestEngine(initial_capital=100000.0)
    results = engine.run(df_featured, signals)
    
    # 6. Calculate Risk Metrics
    risk_report = RiskMetrics.get_summary_report(
        results['strategy_returns'], 
        results['equity_curve']
    )
    
    print("\n" + "="*50)
    print(f"XGBOOST FORECASTING BACKTEST AUDIT: {ticker}")
    print("="*50)
    for metric, value in risk_report.items():
        if "return" in metric or "volatility" in metric or "drawdown" in metric or "var" in metric:
            print(f"{metric.replace('_', ' ').title()}: {value*100:.3f}%")
        else:
            print(f"{metric.replace('_', ' ').title()}: {value:.3f}")
    print("="*50 + "\n")

    # Save results
    output_path = f"./data/{ticker}_backtest_results.parquet"
    results.to_parquet(output_path)
    logger.info(f"Vectorized backtest outputs cached to: {output_path}")

if __name__ == "__main__":
    try:
        asyncio.run(run_strategy_backtest("AAPL"))
    except KeyboardInterrupt:
        logger.warning("Backtest aborted by user.")
