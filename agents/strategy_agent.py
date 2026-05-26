from typing import Dict, Any, Optional
from loguru import logger
from agents.base import BaseAgent

class StrategyAgent(BaseAgent):
    """
    Agent specialized in strategy synthesis and hypothesis generation.
    It takes insights from Research and Quant agents to propose actionable rules.
    """
    def __init__(self, name: str):
        system_prompt = (
            "You are a Hedge Fund Strategy Developer. Your goal is to combine "
            "fundamental sentiment and technical indicators into a coherent "
            "trading strategy with clear Entry, Exit, and Stop-Loss rules."
        )
        super().__init__(name, system_prompt)

    def generate_strategy_code(self, ticker: str, hypothesis: str, quant_data: Dict, llm: Any) -> str:
        """
        Transforms the strategy hypothesis into executable Python code.
        """
        logger.info(f"Generating Python code for strategy hypothesis: {ticker}...")
        
        prompt = (
            f"You are an expert Python Quant Developer. Your task is to implement the following trading hypothesis for {ticker} as a Python class.\n\n"
            f"HYPOTHESIS:\n{hypothesis}\n\n"
            f"QUANT METRICS:\n{quant_data.get('metrics', {})}\n\n"
            f"STRICT REQUIREMENTS:\n"
            f"1. Name the class 'AIGeneratedStrategy'.\n"
            f"2. Inherit from 'BaseStrategy'.\n"
            f"3. Implement 'generate_signals(self, df: pd.DataFrame) -> pd.Series'.\n"
            f"4. YFINANCE COLUMNS: Always use capitalized names: df['Close'], df['Open'], df['High'], df['Low'], df['Volume'].\n"
            f"5. TA LIBRARY PATHS: \n"
            f"   - RSI is in 'ta.momentum.RSIIndicator(df['Close'], ...)'.\n"
            f"   - MACD is in 'ta.trend.MACD(df['Close'], ...)'.\n"
            f"   - Bollinger Bands are in 'ta.volatility.BollingerBands(df['Close'], ...)'.\n"
            f"6. Return a Series of 1 (Long), -1 (Short), or 0 (Flat).\n"
            f"7. Output ONLY the raw Python code. No explanations, no markdown blocks.\n\n"
            f"CODE TEMPLATE:\n"
            f"import pandas as pd\n"
            f"import numpy as np\n"
            f"import ta\n"
            f"from backtesting.engine import BaseStrategy\n\n"
            f"class AIGeneratedStrategy(BaseStrategy):\n"
            f"    def generate_signals(self, df: pd.DataFrame) -> pd.Series:\n"
            f"        # Your logic here\n"
        )
        
        code = self.chat(prompt, llm=llm)
        # Clean up any potential markdown formatting if the LLM adds it
        code = code.replace("```python", "").replace("```", "").strip()
        return code

    def fix_strategy_code(self, ticker: str, original_code: str, error_message: str, llm: Any) -> str:
        """
        Self-Correction: Attempts to fix code that failed during execution.
        """
        logger.warning(f"Self-correction triggered for {ticker}...")
        
        prompt = (
            f"Your previous Python code for {ticker} failed with the following error:\n"
            f"ERROR: {error_message}\n\n"
            f"ORIGINAL CODE:\n{original_code}\n\n"
            f"Task: Fix the code. Ensure all library imports are correct and columns exist.\n"
            f"STRICT REQUIREMENTS:\n"
            f"1. Name the class 'AIGeneratedStrategy'.\n"
            f"2. Inherit from 'BaseStrategy'.\n"
            f"3. Return ONLY the raw Python code. No explanations.\n"
        )
        
        fixed_code = self.chat(prompt, llm=llm)
        fixed_code = fixed_code.replace("```python", "").replace("```", "").strip()
        return fixed_code


    def propose_strategy(self, ticker: str, research_data: Dict, quant_data: Dict, llm: Any) -> Dict[str, Any]:
        """
        Generates a strategy proposal based on input data.
        """
        logger.info(f"Generating strategy proposal for {ticker}...")
        
        prompt = (
            f"Ticker: {ticker}\n\n"
            f"RESEARCH INSIGHTS:\n{research_data.get('sentiment_analysis', 'No data')}\n\n"
            f"QUANTITATIVE ANALYSIS:\n{quant_data.get('regime_analysis', 'No data')}\n\n"
            f"Metrics Summary: {quant_data.get('metrics', {})}\n\n"
            "Task: Propose a trading strategy. Include:\n"
            "1. Strategy Name\n"
            "2. Rationale (Why should this work?)\n"
            "3. Entry Signals (When to buy/sell)\n"
            "4. Exit Signals (When to close)\n"
            "5. Risk Management (Stop-loss, Position sizing suggestion)"
        )
        
        proposal = self.chat(prompt, llm=llm)
        
        return {
            "ticker": ticker,
            "strategy_proposal": proposal
        }

if __name__ == "__main__":
    pass
