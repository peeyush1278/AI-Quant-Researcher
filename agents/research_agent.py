import pandas as pd
import yfinance as yf
from loguru import logger
from typing import List, Dict, Optional, Any
from agents.base import BaseAgent

class ResearchAgent(BaseAgent):
    """
    Agent specialized in market research, news analysis, and sentiment scoring.
    """
    def __init__(self, name: str):
        system_prompt = (
            "You are an expert Financial Research Analyst. "
            "Your goal is to analyze news articles and provide a sentiment score (-1 to 1) "
            "and a brief summary of the impact on the stock."
        )
        super().__init__(name, system_prompt)

    def tool_get_news(self, ticker: str, limit: int = 5) -> List[Dict]:
        """
        Fetches recent news for a ticker using yfinance with robust nested key checking.
        """
        logger.info(f"Fetching news for {ticker} via yfinance...")
        try:
            stock = yf.Ticker(ticker)
            news = stock.news[:limit]
            
            processed_news = []
            for n in news:
                # Handle potential nesting in newer yfinance versions
                content = n.get('content', n) # Fallback to item itself
                title = content.get('title', n.get('title', 'No Title'))
                
                # Handle link
                link = content.get('canonicalUrl', {}).get('url', n.get('link', '#'))
                
                # Handle publisher
                publisher = n.get('provider', {}).get('displayName', n.get('publisher', 'Unknown'))
                
                processed_news.append({
                    "title": title,
                    "link": link,
                    "publisher": publisher
                })
            return processed_news
        except Exception as e:
            logger.error(f"yfinance news fetch failed: {e}.")
            return []



    def analyze_sentiment(self, news_items: List[Dict], llm: Any) -> str:
        """
        Uses the LLM to analyze sentiment of the provided news.
        """
        if not news_items:
            return "No news items to analyze."

        context = "\n".join([f"- {n['title']}" for n in news_items])
        prompt = (
            f"Analyze the following news headlines and provide a combined sentiment score "
            f"between -1 (bearish) and 1 (bullish). Briefly explain why.\n\n"
            f"News:\n{context}\n\n"
            f"Analysis:"
        )
        return self.chat(prompt, llm=llm)

    def generate_research_report(self, ticker: str, llm: Any, past_context: Optional[str] = None) -> Dict:
        """
        Full workflow: Get news -> Analyze sentiment -> Format report.
        Includes past context for RAG reliability.
        """
        news = self.tool_get_news(ticker)
        
        # Combine current news with past memories for the LLM
        analysis_input = news
        if past_context:
            analysis_input.append({"title": f"PAST RESEARCH CONTEXT: {past_context}", "link": "", "publisher": "Memory"})

        sentiment = self.analyze_sentiment(analysis_input, llm=llm)
        
        report = {
            "ticker": ticker,
            "news_count": len(news),
            "recent_news": news,
            "sentiment_analysis": sentiment
        }
        return report


