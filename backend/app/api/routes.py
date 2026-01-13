"""API route handlers."""
from fastapi import APIRouter, HTTPException
from app.api.models import (
    QueryRequest,
    QueryResponse,
    DailyBriefResponse,
    HealthResponse,
    ErrorResponse,
)
from app.db.connection import db
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Check API and database health."""
    db_status = "disconnected"
    
    try:
        if db.pool:
            await db.fetchval("SELECT 1")
            db_status = "connected"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = f"error: {str(e)}"
    
    return HealthResponse(
        status="healthy" if db_status == "connected" else "degraded",
        database=db_status
    )


@router.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest) -> QueryResponse:
    """
    Main query endpoint that handles both RAG and NL2SQL queries.
    
    Mode can be:
    - 'auto': Automatically determine the best approach
    - 'rag': Force RAG-based answer with citations
    - 'sql': Force NL2SQL query execution
    """
    # TODO: Implement query routing and processing
    # This will be implemented in Phase 2
    raise HTTPException(
        status_code=501,
        detail=ErrorResponse(
            error="Query endpoint not yet implemented",
            suggestion="This feature is coming in Phase 2"
        ).model_dump()
    )


@router.get("/daily-brief", response_model=DailyBriefResponse)
async def daily_brief() -> DailyBriefResponse:
    """
    Get the daily market brief with top movers and headlines.
    """
    # TODO: Implement daily brief
    # This will be implemented in Phase 2
    raise HTTPException(
        status_code=501,
        detail=ErrorResponse(
            error="Daily brief endpoint not yet implemented",
            suggestion="This feature is coming in Phase 2"
        ).model_dump()
    )
