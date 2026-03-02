"""API route handlers."""
from fastapi import APIRouter, HTTPException
from datetime import datetime
import logging
import time

from app.api.models import (
    QueryRequest,
    QueryResponse,
    DailyBriefResponse,
    HealthResponse,
    ErrorResponse,
    Citation,
    TopMover,
)
from app.db.connection import db
from app.services.query_router import determine_mode, extract_tickers, get_query_context, detect_out_of_scope
from app.services.rag.retriever import retrieve_chunks, format_context_for_llm
from app.services.rag.generator import generate_rag_answer, generate_no_context_response
from app.services.nl2sql.generator import generate_sql, generate_sql_summary
from app.services.nl2sql.guardrails import execute_safe_sql, SQLValidationError
from app.services.data_pipeline.prices import get_top_movers
from app.services.data_pipeline.news import get_recent_news
from app.services import scheduler as pipeline_scheduler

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
    start_time = time.time()
    
    history = [h.model_dump() for h in request.conversation_history]

    try:
        # Check if question is about assets outside the database
        out_of_scope = detect_out_of_scope(request.question)
        if out_of_scope:
            logger.info(f"Out-of-scope query: {out_of_scope['category']}")
            total_latency = int((time.time() - start_time) * 1000)
            return QueryResponse(
                success=True,
                answer=out_of_scope["suggestion"],
                citations=[],
                sql_query=None,
                data=None,
                latency_ms=total_latency,
            )

        # Determine query mode
        mode = determine_mode(request.question, request.mode)
        context = get_query_context(request.question)
        
        logger.info(f"Processing query in {mode} mode: {request.question[:50]}...")
        
        if mode == "sql":
            return await handle_sql_query(request.question, start_time, history)
        else:
            return await handle_rag_query(request.question, context, start_time, history)
            
    except SQLValidationError as e:
        logger.warning(f"SQL validation failed: {e}")
        raise HTTPException(
            status_code=400,
            detail=ErrorResponse(
                error=f"Invalid query: {str(e)}",
                suggestion="Try rephrasing your question or use mode='rag' for news-based answers"
            ).model_dump()
        )
    except Exception as e:
        logger.error(f"Query error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                error="Something went wrong processing your query",
                suggestion="Please try again or rephrase your question"
            ).model_dump()
        )


async def handle_sql_query(question: str, start_time: float, conversation_history: list[dict] | None = None) -> QueryResponse:
    """Handle a SQL-based query."""
    # Generate SQL
    sql_result = await generate_sql(question, conversation_history)
    
    if not sql_result["success"]:
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                error="Failed to generate SQL query",
                suggestion="Try rephrasing your question"
            ).model_dump()
        )
    
    sql = sql_result["sql"]
    
    # Execute the query safely
    data = await execute_safe_sql(db, sql)
    
    # Generate summary
    summary = await generate_sql_summary(question, data)
    
    total_latency = int((time.time() - start_time) * 1000)
    
    return QueryResponse(
        success=True,
        answer=summary,
        citations=[],
        sql_query=sql,
        data=data,
        latency_ms=total_latency
    )


async def handle_rag_query(question: str, context: dict, start_time: float, conversation_history: list[dict] | None = None) -> QueryResponse:
    """Handle a RAG-based query."""
    tickers = context.get("tickers", [])
    
    # Determine time filter based on context
    days_back = None
    if context.get("time_context") == "7d":
        days_back = 7
    elif context.get("time_context") == "30d":
        days_back = 30
    
    # Retrieve relevant chunks
    chunks = await retrieve_chunks(
        query=question,
        tickers=tickers if tickers else None,
        days_back=days_back,
        top_k=5
    )
    
    if not chunks:
        result = await generate_no_context_response(question, conversation_history)
        total_latency = int((time.time() - start_time) * 1000)
        return QueryResponse(
            success=True,
            answer=result["answer"],
            citations=[],
            sql_query=None,
            data=None,
            latency_ms=total_latency
        )
    
    # Format context for LLM
    formatted_context = format_context_for_llm(chunks)
    
    # Generate answer with conversation context
    result = await generate_rag_answer(question, formatted_context, chunks, conversation_history)
    
    # Convert citations to model format
    citations = []
    for cit in result["citations"]:
        try:
            published_at = cit.get("published_at")
            if published_at and isinstance(published_at, str):
                published_at = datetime.fromisoformat(published_at.replace('Z', '+00:00'))
            elif not published_at:
                published_at = datetime.now()
                
            citations.append(Citation(
                index=cit["index"],
                title=cit["title"],
                source=cit["source"],
                url=cit["url"],
                published_at=published_at
            ))
        except Exception as e:
            logger.warning(f"Error parsing citation: {e}")
            continue
    
    total_latency = int((time.time() - start_time) * 1000)
    
    return QueryResponse(
        success=True,
        answer=result["answer"],
        citations=citations,
        sql_query=None,
        data=None,
        latency_ms=total_latency
    )


@router.get("/daily-brief", response_model=DailyBriefResponse)
async def daily_brief() -> DailyBriefResponse:
    """
    Get the daily market brief with top movers and headlines.
    """
    try:
        # Get top movers
        movers = await get_top_movers(limit=5)
        
        # Convert to TopMover models
        top_gainers = []
        for g in movers.get("gainers", []):
            top_gainers.append(TopMover(
                ticker=g["ticker"],
                close=float(g["close"]),
                change_pct=float(g["change_pct"]),
                volume=int(g["volume"])
            ))
        
        top_losers = []
        for l in movers.get("losers", []):
            top_losers.append(TopMover(
                ticker=l["ticker"],
                close=float(l["close"]),
                change_pct=float(l["change_pct"]),
                volume=int(l["volume"])
            ))
        
        # Get recent headlines
        news = await get_recent_news(days=1, limit=10)
        headlines = []
        for article in news:
            headlines.append({
                "title": article.get("title", ""),
                "source": article.get("source", ""),
                "url": article.get("url", ""),
                "tickers": article.get("tickers", []),
                "published_at": article.get("published_at").isoformat() if article.get("published_at") else None
            })
        
        return DailyBriefResponse(
            success=True,
            date=datetime.now(),
            top_gainers=top_gainers,
            top_losers=top_losers,
            headlines=headlines
        )
        
    except Exception as e:
        logger.error(f"Daily brief error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                error="Failed to generate daily brief",
                suggestion="Please try again later"
            ).model_dump()
        )


@router.get("/pipeline/status")
async def pipeline_status() -> dict:
    """
    Return the current state of the background data pipeline scheduler.

    Fields:
    - last_run_at: ISO timestamp of last run (UTC)
    - next_run_at: ISO timestamp of next scheduled run (UTC)
    - last_run_status: "success" | "partial" | "error" | "running" | "never_run"
    - last_run_results: counts from each pipeline stage
    - run_count: total runs since server start
    - is_running: true if a run is currently in progress
    """
    return pipeline_scheduler.get_status()


@router.post("/pipeline/trigger")
async def pipeline_trigger() -> dict:
    """
    Manually trigger an immediate incremental pipeline run.
    Returns instantly; check /api/pipeline/status for progress.
    """
    return await pipeline_scheduler.trigger_now()
