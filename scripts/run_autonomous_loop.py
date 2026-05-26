import asyncio
import argparse
import os
import sys
import json
from datetime import datetime

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from loguru import logger
from orchestration.orchestrator import HedgeFundOrchestrator

async def main():
    parser = argparse.ArgumentParser(description="Run the Autonomous AI Quant Research Loop.")
    parser.add_argument("--tickers", type=str, default="AAPL,BTC-USD", help="Comma-separated tickers")
    parser.add_argument("--models_dir", type=str, default="./models", help="Directory containing GGUF models")
    parser.add_argument("--output_dir", type=str, default="./research_outputs", help="Directory to save results")
    args = parser.parse_args()

    # Ensure output directory exists
    os.makedirs(args.output_dir, exist_ok=True)

    # 1. Initialize Orchestrator
    logger.info("Initializing Autonomous AI Quant Research Lab...")
    orchestrator = HedgeFundOrchestrator(models_dir=args.models_dir)
    
    ticker_list = [t.strip() for t in args.tickers.split(",")]
    
    all_results = {}
    
    # 2. Run Loop
    for ticker in ticker_list:
        logger.info(f"\n{'='*20} Processing {ticker} {'='*20}")
        
        # Check if data exists for ticker
        data_path = f"./data/{ticker}_1d.parquet"
        if not os.path.exists(data_path):
            logger.warning(f"No historical data found for {ticker} at {data_path}. Skipping...")
            continue
            
        result = await orchestrator.run_full_research_cycle(ticker)
        all_results[ticker] = result
        
        # Save individual result
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(args.output_dir, f"{ticker}_research_{timestamp}.json")
        
        with open(output_file, 'w') as f:
            json.dump(result, f, indent=4)
            
        logger.info(f"Results saved to {output_file}")

    # 3. Summary Report
    logger.success(f"\nAutonomous research completed for {len(all_results)} tickers.")
    for ticker, res in all_results.items():
        if "error" in res:
            logger.error(f" - {ticker}: FAILED ({res['error']})")
        else:
            sentiment = res.get('research', {}).get('sentiment_analysis', 'N/A')[:100] + "..."
            approved = "YES" if res.get('risk', {}).get('approved') else "NO"
            logger.info(f" - {ticker}: Processed. Approved: {approved}. Sentiment: {sentiment}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.warning("Autonomous loop stopped by user.")
