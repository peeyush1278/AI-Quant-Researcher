import os
import sys
import uuid
import glob
import pandas as pd
from datetime import datetime
from typing import Dict, Any, List
from fastapi import APIRouter, BackgroundTasks, HTTPException, Depends
from sqlalchemy.orm import Session
from loguru import logger

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from orchestration.orchestrator import HedgeFundOrchestrator
from portfolio.optimizer import PortfolioOptimizer
from pipelines.ingestion import DataIngestor
from backend.system_utils import get_system_stats

try:
    from backend.database import get_db, ResearchJob
except ImportError:
    from database import get_db, ResearchJob

router = APIRouter()

# Capture logs for the frontend Live Reasoning Trace
global_logs: List[Dict[str, Any]] = []

def log_sink(message):
    record = message.record
    log_entry = {
        "timestamp": record["time"].strftime("%H:%M:%S"),
        "level": record["level"].name,
        "message": record["message"],
    }
    global_logs.append(log_entry)
    if len(global_logs) > 40:
        global_logs.pop(0)

# Add the sink to loguru
logger.add(log_sink, level="INFO", format="{message}", filter=lambda record: "orchestration" in record["name"] or "agents" in record["name"] or "main" in record["name"])

orchestrator = HedgeFundOrchestrator()
portfolio_optimizer = PortfolioOptimizer()
data_ingestor = DataIngestor()

async def execute_research_task(job_id: str, ticker: str, db_session_factory):
    """
    Background task to run the full research cycle and persist results in PostgreSQL.
    """
    logger.info(f"Background worker picked up research job {job_id} for {ticker}")
    db: Session = db_session_factory()
    try:
        # Update job status in PostgreSQL to 'processing'
        db_job = db.query(ResearchJob).filter(ResearchJob.job_id == job_id).first()
        if db_job:
            db_job.status = "processing"
            db.commit()

        # Run the full orchestrator research loop
        result = await orchestrator.run_full_research_cycle(ticker)
        
        # Reload db_job to avoid stale session errors
        db_job = db.query(ResearchJob).filter(ResearchJob.job_id == job_id).first()
        if not db_job:
            logger.error(f"Research job {job_id} not found in database during completion.")
            return

        if "error" in result:
            db_job.status = "failed"
            db_job.error = result["error"]
        else:
            db_job.status = "completed"
            db_job.result = result
            
        db_job.finished_at = datetime.utcnow()
        db.commit()
        logger.success(f"Job {job_id} completed successfully and saved to PostgreSQL.")

    except Exception as e:
        logger.error(f"Job {job_id} encountered critical exception: {e}")
        try:
            db_job = db.query(ResearchJob).filter(ResearchJob.job_id == job_id).first()
            if db_job:
                db_job.status = "failed"
                db_job.error = str(e)
                db_job.finished_at = datetime.utcnow()
                db.commit()
        except Exception as db_err:
            logger.error(f"Failed to record execution error in PostgreSQL: {db_err}")
    finally:
        db.close()

@router.post("/research/{ticker}")
async def start_research(ticker: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """
    Starts a new autonomous research cycle for a ticker and queues it in PostgreSQL.
    """
    job_id = str(uuid.uuid4())
    ticker_clean = ticker.upper().strip()
    
    # Store job in Postgres
    new_job = ResearchJob(
        job_id=job_id,
        ticker=ticker_clean,
        status="queued"
    )
    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    
    # Import session creator specifically for background task to avoid thread boundary issues
    from backend.database import SessionLocal
    background_tasks.add_task(execute_research_task, job_id, ticker_clean, SessionLocal)
    
    return {"job_id": job_id, "status": "queued"}

@router.get("/research/status/{job_id}")
async def get_research_status(job_id: str, db: Session = Depends(get_db)):
    """
    Polls the status of a specific research job from PostgreSQL.
    """
    job = db.query(ResearchJob).filter(ResearchJob.job_id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Research job not found")
    
    return {
        "job_id": job.job_id,
        "ticker": job.ticker,
        "status": job.status,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "finished_at": job.finished_at.isoformat() if job.finished_at else None,
        "error": job.error,
        "result": job.result
    }

@router.get("/research/recent")
async def get_recent_research(db: Session = Depends(get_db)):
    """
    Returns a list of the 10 most recent research jobs from PostgreSQL.
    """
    jobs = db.query(ResearchJob).order_by(ResearchJob.created_at.desc()).limit(10).all()
    return [
        {
            "job_id": job.job_id,
            "ticker": job.ticker,
            "status": job.status,
            "created_at": job.created_at.isoformat() if job.created_at else None,
            "finished_at": job.finished_at.isoformat() if job.finished_at else None,
            "error": job.error,
            "result": job.result
        } for job in jobs
    ]

@router.get("/logs")
async def get_logs():
    """
    Returns the most recent system logs for the Live Reasoning Trace.
    """
    return global_logs

@router.get("/models/status")
async def get_models_status():
    """
    Returns the status of local models and their roles.
    """
    try:
        available = orchestrator.model_manager.scan_models(force=True)
    except Exception:
        available = []

    roles = {}
    for role, path in orchestrator.model_manager.roles.items():
        roles[role] = os.path.basename(path) if path else None

    current = os.path.basename(orchestrator.model_manager.current_model_path) if orchestrator.model_manager.current_model_path else None
    
    return {
        "available_models": available,
        "roles": roles,
        "current_model": current
    }

@router.get("/system/stats")
async def get_system_spec_stats():
    """
    Exposes actual resource metrics (CPU, RAM) from system_utils.
    """
    stats = get_system_stats()
    
    # Enrich stats with current models loading info
    current_model = orchestrator.model_manager.current_model_path
    stats["current_loaded_model"] = os.path.basename(current_model) if current_model else "None (Unloaded)"
    return stats

@router.post("/portfolio/optimize")
async def optimize_portfolio(payload: Dict[str, List[str]]):
    """
    Takes a list of tickers, loads their daily returns, and runs mean-variance optimization.
    """
    tickers = payload.get("tickers")
    if not tickers or len(tickers) < 2:
        raise HTTPException(status_code=400, detail="Must provide at least 2 tickers for portfolio optimization.")
    
    tickers = [t.upper().strip() for t in tickers]
    logger.info(f"Request received to optimize allocation weights for: {tickers}")
    
    returns_dict = {}
    for ticker in tickers:
        data_path = os.path.join(orchestrator.data_dir, f"{ticker}_1d.parquet")
        
        # Auto-download if missing
        if not os.path.exists(data_path):
            logger.info(f"Historical data missing for {ticker} during optimization. Downloading...")
            await data_ingestor.fetch_historical_data(ticker)
            
        if os.path.exists(data_path):
            try:
                df = pd.read_parquet(data_path)
                # Calculate daily return percent change
                returns_dict[ticker] = df['Close'].pct_change()
            except Exception as read_err:
                logger.error(f"Failed to read parquet data for {ticker}: {read_err}")
                
    if len(returns_dict) < 2:
        raise HTTPException(status_code=400, detail="Could not read sufficient historical returns data to build covariance matrix.")
        
    try:
        # Align return series on date Index and drop missing rows
        merged_df = pd.DataFrame(returns_dict).dropna()
        if merged_df.empty:
            raise ValueError("Merged dataframe of daily returns is empty. Make sure tickers have aligned dates.")
            
        optimal_weights = portfolio_optimizer.calculate_optimal_weights(merged_df)
        
        # Calculate brief summary stats
        means = merged_df.mean() * 252
        covs = merged_df.cov() * 252
        
        weights_array = [optimal_weights.get(ticker, 0.0) for ticker in merged_df.columns]
        p_ret = float(sum(means * weights_array))
        p_vol = float((merged_df.cov().values.dot(weights_array).dot(weights_array) * 252) ** 0.5)
        p_sharpe = float((p_ret - portfolio_optimizer.risk_free_rate) / p_vol) if p_vol > 0 else 0.0
        
        return {
            "status": "success",
            "weights": optimal_weights,
            "metrics": {
                "expected_annual_return": round(p_ret, 4),
                "expected_annual_volatility": round(p_vol, 4),
                "portfolio_sharpe_ratio": round(p_sharpe, 2)
            }
        }
    except Exception as e:
        logger.error(f"Portfolio optimization failure: {e}")
        raise HTTPException(status_code=500, detail=f"Portfolio optimization engine failed: {str(e)}")

@router.get("/data/inventory")
async def get_data_inventory():
    """
    Lists available data files in the data directory.
    """
    files = glob.glob(os.path.join(orchestrator.data_dir, "*.parquet"))
    return [os.path.basename(f) for f in files]
