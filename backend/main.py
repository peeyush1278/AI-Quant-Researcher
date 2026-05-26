import os
import sys
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from dotenv import load_dotenv

# Add project root to sys.path to handle sibling imports when running from backend/
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from backend.routes import router as api_router
except ImportError:
    import routes as api_router

# Load environment variables
load_dotenv()

app = FastAPI(
    title="AI Quant Research Platform API",
    description="Backend services for autonomous quantitative research",
    version="0.1.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routes
app.include_router(api_router, prefix="/api/v1")

try:
    from backend.database import init_db
except ImportError:
    from database import init_db

@app.on_event("startup")
async def startup_event():
    logger.info("Initializing AI Quant Research Platform Backend...")
    # Ensure data directory exists
    os.makedirs("./data", exist_ok=True)
    os.makedirs("./models", exist_ok=True)
    os.makedirs("./research_outputs", exist_ok=True)
    
    # Initialize DB schema
    init_db()

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down AI Quant Research Platform Backend...")

@app.get("/")
async def root():
    return {
        "status": "online", 
        "message": "AI Quant Research Platform API is running",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "services": {
            "api": "online",
            "database": "connected",  # Mocked for now
            "redis": "connected",     # Mocked for now
            "qdrant": "connected"      # Mocked for now
        }
    }

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
