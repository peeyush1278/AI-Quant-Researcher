from typing import Dict, Any
from agents.base import BaseAgent
from loguru import logger

class CriticAgent(BaseAgent):
    """
    Evaluates strategies for overfitting, robustness, and logical consistency.
    Challenges weak strategies and identifies potential pitfalls.
    """
    def __init__(self, name: str = "ResearchCritic"):
        system_prompt = (
            "You are an Elite Quant Critic. Your goal is to find flaws in trading strategies. "
            "Look for evidence of overfitting (look-ahead bias, excessive parameter tuning), "
            "unrealistic transaction costs, and lack of statistical significance. "
            "Be harsh but constructive."
        )
        super().__init__(name, system_prompt)

    def evaluate_strategy(self, ticker: str, strategy_proposal: str, backtest_results: Dict[str, Any], llm: Any) -> Dict[str, Any]:
        """
        Critiques a strategy and its backtest performance.
        """
        prompt = (
            f"Critique the following strategy for {ticker}:\n\n"
            f"STRATEGY PROPOSAL:\n{strategy_proposal}\n\n"
            f"BACKTEST RESULTS:\n{backtest_results}\n\n"
            "Identify 3 potential risks or flaws and give an overall 'Robustness Score' (0-100)."
        )

        response = self.chat(prompt, llm)
        return {"critique": response}
