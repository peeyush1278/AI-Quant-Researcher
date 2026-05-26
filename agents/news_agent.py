import yfinance as yf
from typing import List, Dict, Any
from agents.base import BaseAgent
from loguru import logger

class NewsIntelligenceAgent(BaseAgent):
    """
    Analyzes financial news, sentiments, and event correlations.
    """
    def __init__(self, name: str = "NewsIntelligence"):
        system_prompt = (
            "You are a Senior Financial News Analyst. Your task is to extract market sentiment, "
            "identify key events (earnings, M&A, macro), and correlate them with potential stock price movements. "
            "Be objective and focus on quantifiable impacts."
        )
        super().__init__(name, system_prompt)

    def fetch_news(self, ticker: str) -> List[Dict[str, Any]]:
        """
        Fetches recent news for a ticker using yfinance.
        """
        logger.info(f"Fetching news for {ticker}...")
        try:
            t = yf.Ticker(ticker)
            news = t.news
            return news if news else []
        except Exception as e:
            logger.error(f"Failed to fetch news for {ticker}: {e}")
            return []

    def analyze_sentiment(self, ticker: str, news: List[Dict[str, Any]], llm: Any) -> Dict[str, Any]:
        """
        Performs sentiment analysis on news snippets using the LLM.
        """
        if not news:
            return {"sentiment": "neutral", "score": 0, "summary": "No news available."}

        # Prepare context from news snippets
        news_context = ""
        for item in news[:5]: # Top 5 recent news
            news_context += f"- Title: {item.get('title')}\n  Snippet: {item.get('publisher')}\n"

        prompt = (
            f"Analyze the following news for {ticker} and provide a sentiment score (-1 to 1) "
            f"and a brief summary of key events:\n\n{news_context}\n\n"
            "Format: JSON with keys 'sentiment_score', 'sentiment_label' (Bullish/Bearish/Neutral), and 'key_events' (list)."
        )

        response = self.chat(prompt, llm)
        
        # In a real app, we'd use a structured output parser. 
        # For now, we'll try to extract the content.
        return {
            "raw_analysis": response,
            "news_count": len(news)
        }
