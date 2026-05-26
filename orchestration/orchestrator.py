import asyncio
import os
import datetime
import pandas as pd
from datetime import datetime
from loguru import logger
from typing import Dict, Any, List

from orchestration.model_manager import ModelManager
from agents.research_agent import ResearchAgent
from agents.quant_agent import QuantAgent
from agents.strategy_agent import StrategyAgent
from agents.risk_agent import RiskAgent
from agents.news_agent import NewsIntelligenceAgent
from agents.critic_agent import CriticAgent
from vector_db.vector_service import VectorService
from memory.rag_memory import RAGMemory
from orchestration.strategy_executor import StrategyExecutor
from pipelines.ingestion import DataIngestor

class HedgeFundOrchestrator:
    """
    The 'CEO' of the autonomous hedge fund. Coordinates agents and manages
    the model lifecycle to optimize RAM and persistent memory.
    """
    def __init__(self, models_dir: str = "./models"):
        self.model_manager = ModelManager(models_dir=models_dir)
        self.model_manager.scan_models()
        self.model_manager.assign_roles()
        
        # Initialize Memory & Execution
        self.vector_service = VectorService()
        self.memory = RAGMemory(self.vector_service, self.model_manager)
        self.executor = StrategyExecutor()
        self.ingestor = DataIngestor()
        
        # Robust Data Path Discovery
        self.data_dir = os.path.abspath(os.path.join(os.getcwd(), "data"))
        if not os.path.exists(self.data_dir):
            self.data_dir = os.path.abspath(os.path.join(os.path.dirname(os.getcwd()), "data"))
        
        logger.info(f"Orchestrator initialized. Data directory: {self.data_dir}")
        
        # Initialize Agents
        self.agents = {
            "research": ResearchAgent(name="ResearchAnalyst"),
            "news": NewsIntelligenceAgent(name="NewsAnalyst"),
            "quant": QuantAgent(name="QuantScientist"),
            "strategy": StrategyAgent(name="StrategyDeveloper"),
            "risk": RiskAgent(name="RiskManager"),
            "critic": CriticAgent(name="ResearchCritic"),
        }
        
    async def run_full_research_cycle(self, ticker: str) -> Dict[str, Any]:
        """
        Executes a complete research cycle with Autonomous Code Generation.
        """
        logger.info(f"Starting full autonomous research cycle for {ticker}...")
        results = {"ticker": ticker, "timestamp": datetime.now().isoformat()}
        
        try:
            # 0. Memory Recall
            logger.info(f"Recalling past memories for {ticker}...")
            past_context = self.memory.query_past_research(f"What do we know about {ticker}?")
            results["past_context"] = past_context

            # 1. Market Research & News Sentiment
            with self.model_manager.model_context(role="brain") as llm:
                logger.info("--- Step 1: Research Agent ---")
                results["research"] = self.agents["research"].generate_research_report(
                    ticker, llm, past_context=results["past_context"]
                )
                
                logger.info("--- Step 1b: News Intelligence Agent ---")
                news_data = self.agents["news"].fetch_news(ticker)
                results["news"] = self.agents["news"].analyze_sentiment(ticker, news_data, llm)
                
            # 2. Quantitative Analysis & Forecasting
            with self.model_manager.model_context(role="worker") as llm:
                logger.info("--- Step 2: Quant Agent & Forecasting ---")
                data_path = os.path.join(self.data_dir, f"{ticker}_1d.parquet")
                
                # Check if data exists, if not, download it
                if not os.path.exists(data_path):
                    logger.warning(f"Data file {data_path} missing. Attempting to download...")
                    await self.ingestor.fetch_historical_data(ticker)
                
                # Load the dataframe
                df = pd.read_parquet(data_path)
                
                # Run Quantitative Analysis
                results["quant"] = self.agents["quant"].analyze_ticker_stats(ticker, data_path, llm)
                
                # Run ML Forecasting
                logger.info("--- Step 2b: Running ML Forecasting Engine ---")
                try:
                    from forecasting.xgboost_model import XGBoostForecaster
                    from forecasting.lstm_model import LSTMForecaster
                    from pipelines.features import FeatureEngineer
                    
                    fe = FeatureEngineer()
                    df_featured = fe.add_technical_indicators(df.copy())
                    
                    # 1. XGBoost Forecaster (Predict returns)
                    xgb_model = XGBoostForecaster()
                    xgb_model.train(df_featured, target_col="target")
                    X_features = df_featured.drop(columns=["target"])
                    xgb_preds = xgb_model.predict(X_features)
                    
                    # 2. LSTM Forecaster (Predict prices, fast training)
                    lstm_model = LSTMForecaster()
                    lstm_model.train(df.copy(), target_col="Close", epochs=5)
                    lstm_preds = lstm_model.predict(df[["Close"]])
                    
                    # Store results (last 30 values for clean graphing)
                    results["forecasts"] = {
                        "xgboost": {
                            "last_predicted_return": float(xgb_preds[-1]),
                            "mean_predicted_return": float(xgb_preds.mean()),
                            "predictions": [float(x) for x in xgb_preds[-30:]]
                        },
                        "lstm": {
                            "last_predicted_price": float(lstm_preds[-1]),
                            "mean_predicted_price": float(lstm_preds.mean()),
                            "predictions": [float(x) for x in lstm_preds[-30:]]
                        },
                        "actual_prices": [float(x) for x in df["Close"].iloc[-30:].values],
                        "actual_returns": [float(x) for x in df_featured["returns"].iloc[-30:].values]
                    }
                    logger.success("Forecasting engine completed successfully.")
                except Exception as fe_err:
                    logger.error(f"Forecasting engine encountered an error: {fe_err}")
                    results["forecasts"] = {"error": str(fe_err)}
            
            # 3. Strategy Generation (Hypothesis + Code)
            with self.model_manager.model_context(role="brain") as llm:
                logger.info("--- Step 3: Strategy Agent (Hypothesis) ---")
                results["strategy"] = self.agents["strategy"].propose_strategy(
                    ticker, results["research"], results["quant"], llm
                )
                
                logger.info("--- Step 3b: Strategy Agent (Code Generation) ---")
                with self.model_manager.model_context(role="coder") as llm:
                    results["strategy_code"] = self.agents["strategy"].generate_strategy_code(
                        ticker, results["strategy"]["strategy_proposal"], results["quant"], llm
                    )
            
            # 4. Autonomous Backtesting with Self-Correction
            logger.info("--- Step 4: Strategy Execution ---")
            data_path = os.path.join(self.data_dir, f"{ticker}_1d.parquet")
            df = pd.read_parquet(data_path)
            
            # Initial Attempt
            execution_results = self.executor.run_strategy(ticker, results["strategy_code"], df)
            
            # Self-Correction Loop (Up to 1 retry)
            if execution_results["status"] == "error":
                with self.model_manager.model_context(role="coder") as llm:
                    logger.info("Strategy execution failed. Attempting self-correction...")
                    results["strategy_code"] = self.agents["strategy"].fix_strategy_code(
                        ticker, results["strategy_code"], execution_results["error"], llm
                    )
                    # Retry
                    execution_results = self.executor.run_strategy(ticker, results["strategy_code"], df)
            
            # Remove the raw DataFrame before saving to JSON (it's too big and not serializable)
            if "results_df" in execution_results:
                del execution_results["results_df"]
                
            results["backtest"] = execution_results

            # 5. Risk Assessment & Critique
            with self.model_manager.model_context(role="brain") as llm:
                logger.info("--- Step 5: Risk Agent ---")
                backtest_summary = str(results["backtest"].get("metrics", "No metrics"))
                results["risk"] = self.agents["risk"].evaluate_risk(
                    ticker, results["strategy"]["strategy_proposal"], backtest_summary, llm
                )
                
                logger.info("--- Step 5b: Critic Agent ---")
                results["critic"] = self.agents["critic"].evaluate_strategy(
                    ticker, results["strategy"]["strategy_proposal"], results["backtest"], llm
                )
            
            # 6. Memory Storage
            logger.info(f"Storing new research into long-term memory for {ticker}...")
            sharpe = results.get('backtest', {}).get('metrics', {}).get('sharpe', 0)
            memory_content = f"Sentiment: {results['research']['sentiment_analysis']}. Sharpe: {sharpe}"
            self.memory.store_research(ticker, memory_content)

            logger.success(f"Full research cycle for {ticker} completed.")
            return results

            
        except Exception as e:
            logger.error(f"Error during research cycle for {ticker}: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return {"error": str(e)}

if __name__ == "__main__":
    async def test():
        orchestrator = HedgeFundOrchestrator()
        result = await orchestrator.run_full_research_cycle("AAPL")
        print(result)
        
    asyncio.run(test())
