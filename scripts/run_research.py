import os
import sys
import asyncio
import argparse
from loguru import logger

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from orchestration.model_manager import ModelManager
from agents.research_agent import ResearchAgent

async def run_single_research(ticker: str):
    """
    Executes a single market research sweep for a given ticker
    using the local Brain LLM model.
    """
    logger.info(f"Initializing model manager and scanning models folder for GGUF files...")
    
    # 1. Initialize and detect local models
    manager = ModelManager()
    manager.scan_models(force=True)
    manager.assign_roles()
    
    if not manager.roles["brain"]:
        logger.error("No GGUF models detected in ./models folder. Please download a model first.")
        return
        
    # 2. Instantiate local ResearchAgent
    agent = ResearchAgent(name="ResearchBrain")
    
    logger.info(f"Starting research sequence for: {ticker}...")
    
    # 3. Use the brain model context for inference
    with manager.model_context(role="brain") as llm:
        if not llm:
            logger.error("Failed to load local GGUF model into RAM.")
            return
            
        report = agent.generate_research_report(ticker, llm=llm)
        
        print("\n" + "="*70)
        print(f"ANALYST MARKET RESEARCH SWEEP: {report['ticker']}")
        print("="*70)
        print(f"Total Headlines Audited: {report['news_count']}")
        print("-" * 70)
        for i, news in enumerate(report['recent_news'], 1):
            print(f"{i}. {news['title']} ({news['publisher']})")
            print(f"   URL: {news['link']}")
        
        print("-" * 70)
        print("AUTONOMOUS SENTIMENT AND MARKET OUTLOOK:")
        print(report['sentiment_analysis'])
        print("="*70 + "\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the standalone Research Agent for a specific ticker.")
    parser.add_argument("--ticker", type=str, default="AAPL", help="Stock ticker to research (e.g. AAPL, NVDA)")
    args = parser.parse_args()
    
    try:
        asyncio.run(run_single_research(args.ticker.upper()))
    except KeyboardInterrupt:
        logger.warning("Research sequence aborted by user.")
