import os
import datetime
from sqlalchemy import create_engine, Column, String, DateTime, Text, JSON
from sqlalchemy.orm import declarative_base, sessionmaker
from loguru import logger

# Build connection URL from environment variables
POSTGRES_USER = os.getenv("POSTGRES_USER", "quant_user")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "quant_pass")
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_DB = os.getenv("POSTGRES_DB", "quant_db")

DATABASE_URL = f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"

logger.info(f"Database configuration detected. Connecting to: postgresql://{POSTGRES_USER}:***@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}")

try:
    # Attempt to connect to PostgreSQL
    postgres_engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10
    )
    # Test connection immediately
    with postgres_engine.connect() as conn:
        pass
    
    engine = postgres_engine
    logger.success("Successfully connected to PostgreSQL database.")
except Exception as e:
    logger.warning(f"Could not connect to PostgreSQL database: {e}")
    logger.info("Initializing offline SQLite database fallback (quant_local.db) for zero-docker local mode...")
    
    # Ensure SQLite URL
    SQLITE_URL = "sqlite:///./quant_local.db"
    engine = create_engine(
        SQLITE_URL,
        connect_args={"check_same_thread": False}
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class ResearchJob(Base):
    __tablename__ = "research_jobs"

    job_id = Column(String, primary_key=True, index=True)
    ticker = Column(String, nullable=False, index=True)
    status = Column(String, nullable=False, default="queued")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)
    error = Column(Text, nullable=True)
    result = Column(JSON, nullable=True)

def init_db():
    """
    Initializes PostgreSQL tables if they don't exist.
    """
    logger.info("Initializing PostgreSQL database schema...")
    try:
        Base.metadata.create_all(bind=engine)
        logger.success("PostgreSQL tables successfully initialized.")
    except Exception as e:
        logger.error(f"Error initializing PostgreSQL tables: {e}")
        # Log and proceed: since we want to be resilient in case Postgres is starting up,
        # we don't crash.
        pass

def get_db():
    """
    Dependency to get DB session.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
