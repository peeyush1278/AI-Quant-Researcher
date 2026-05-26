import pandas as pd
import numpy as np
from loguru import logger
from typing import Dict, Any, Optional
from agents.base import BaseAgent
from pipelines.features import FeatureEngineer
from risk.metrics import RiskMetrics

class QuantAgent(BaseAgent):
    """
    Agent specialized in quantitative analysis, factor discovery, and statistical reporting.
    """
    def __init__(self, name: str):
        system_prompt = (
            "You are a Senior Quantitative Analyst. Your task is to interpret "
            "statistical data and technical indicators to identify market regimes, "
            "overbought/oversold conditions, and potential factor exposures."
        )
        super().__init__(name, system_prompt)
        self.fe = FeatureEngineer()

    def analyze_ticker_stats(self, ticker: str, data_path: str, llm: Any) -> Dict[str, Any]:
        """
        Loads data, calculates technicals, and provides a quantitative summary.
        """
        logger.info(f"Quant analysis for {ticker}...")
        try:
            df = pd.read_parquet(data_path)
            if df.empty:
                return {"error": "Empty dataframe"}
            
            # Add technical indicators
            df = self.fe.add_technical_indicators(df)
            
            # Calculate basic stats
            last_row = df.iloc[-1]
            returns = df['returns']
            
            # Mock equity curve for risk metrics (assuming starting at 1.0)
            equity_curve = (1 + returns).cumprod()
            
            risk_report = RiskMetrics.get_summary_report(returns, equity_curve)
            
            # Prepare data for LLM interpretation
            stats_summary = {
                "rsi": round(last_row['rsi'], 2),
                "macd": round(last_row['macd'], 4),
                "volatility_ann": round(risk_report['annualized_volatility'], 4),
                "sharpe": round(risk_report['sharpe_ratio'], 2),
                "current_price": round(last_row['Close'], 2),
                "sma_20_dist": round((last_row['Close'] / last_row['sma_20'] - 1) * 100, 2)
            }
            
            # Ask LLM for regime classification
            prompt = (
                f"Analyze these quantitative metrics for {ticker}:\n"
                f"{stats_summary}\n\n"
                "Classify the current market regime (e.g., Trending Bullish, Trending Bearish, "
                "Mean-Reverting, High Volatility) and provide a brief technical outlook."
            )
            regime_analysis = self.chat(prompt, llm=llm)
            
            return {
                "metrics": stats_summary,
                "risk_report": risk_report,
                "regime_analysis": regime_analysis
            }
            
        except Exception as e:
            logger.error(f"Quant analysis failed for {ticker}: {e}")
            return {"error": str(e)}

if __name__ == "__main__":
    # Test script would go here
    pass
