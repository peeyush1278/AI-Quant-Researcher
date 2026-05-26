from typing import Dict, Any, Optional
from loguru import logger
from agents.base import BaseAgent

class RiskAgent(BaseAgent):
    """
    Agent specialized in risk management and strategy critique.
    Acts as the 'Critic Agent' to challenge weak strategies and detect overfitting.
    """
    def __init__(self, name: str):
        system_prompt = (
            "You are a Chief Risk Officer (CRO). Your goal is to identify "
            "potential pitfalls, hidden risks, and flaws in trading strategies. "
            "You are conservative, skeptical, and focused on capital preservation."
        )
        super().__init__(name, system_prompt)

    def evaluate_risk(self, ticker: str, strategy_proposal: str, backtest_results: Optional[Dict], llm: Any) -> Dict[str, Any]:
        """
        Critiques a strategy and evaluates its risk profile.
        """
        logger.info(f"Evaluating risk for {ticker} strategy...")
        
        prompt = (
            f"Ticker: {ticker}\n"
            f"Proposed Strategy:\n{strategy_proposal}\n\n"
            f"Backtest Results (if any):\n{backtest_results if backtest_results else 'No historical backtest yet.'}\n\n"
            "Task: Provide a critical risk assessment. Address:\n"
            "1. Potential for Overfitting (is the logic too specific?)\n"
            "2. Tail Risk (what event could destroy this strategy?)\n"
            "3. Execution Risk (liquidity, slippage, timing)\n"
            "4. Final Verdict: Approve, Approve with modifications, or Reject."
        )
        
        critique = self.chat(prompt, llm=llm)
        
        return {
            "ticker": ticker,
            "risk_assessment": critique,
            "approved": "Approve" in critique and "Reject" not in critique
        }

if __name__ == "__main__":
    pass
