"""SignalSmith API - Main FastAPI Application."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import logging

from app.api.routes import router
from app.db.connection import db
from app.services import scheduler as pipeline_scheduler

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events."""
    # Startup
    logger.info("Starting SignalSmith API...")
    try:
        await db.connect()
        logger.info("Database connected successfully")
    except Exception as e:
        logger.error(f"Failed to connect to database: {e}")
        raise

    # Start the background data pipeline scheduler (runs every 15 min)
    await pipeline_scheduler.start_scheduler()

    yield

    # Shutdown
    logger.info("Shutting down SignalSmith API...")
    await pipeline_scheduler.stop_scheduler()
    await db.disconnect()
    logger.info("Database disconnected")


app = FastAPI(
    title="SignalSmith API",
    description="Market Intelligence Copilot - RAG + NL2SQL powered answers",
    version="0.1.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # Vite dev server
        "http://localhost:3000",  # Alternative dev port
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api")


@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "name": "SignalSmith API",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/api/health"
    }
