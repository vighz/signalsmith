"""
Background scheduler — runs the data pipeline on a 15-minute interval.

Architecture:
  - Uses APScheduler's AsyncIOScheduler so it shares the FastAPI event loop.
  - Incremental runs (every 15 min) fetch only today's prices + last 24 h of news,
    then embed any unchunked articles.  Full runs (on startup) fetch 1 month of
    prices + 7 days of news so the database is fully seeded.
  - State (last_run, next_run, counts) is kept in memory and exposed via the
    /api/pipeline/status endpoint.
"""
import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.services.data_pipeline.runner import (
    run_price_ingestion,
    run_news_ingestion,
    run_chunking_and_embedding,
)

logger = logging.getLogger(__name__)

# ── In-memory state ────────────────────────────────────────────────────────────

_state: dict = {
    "last_run_at": None,       # datetime (UTC)
    "next_run_at": None,       # datetime (UTC)
    "last_run_status": "never_run",   # "success" | "partial" | "error" | "running"
    "last_run_results": None,  # dict from pipeline
    "run_count": 0,
    "is_running": False,
}


def get_status() -> dict:
    """Return a serialisable snapshot of scheduler state."""
    return {
        "last_run_at": _state["last_run_at"].isoformat() if _state["last_run_at"] else None,
        "next_run_at": _state["next_run_at"].isoformat() if _state["next_run_at"] else None,
        "last_run_status": _state["last_run_status"],
        "last_run_results": _state["last_run_results"],
        "run_count": _state["run_count"],
        "is_running": _state["is_running"],
    }


# ── Pipeline jobs ──────────────────────────────────────────────────────────────

async def run_incremental_pipeline() -> dict:
    """
    Fast incremental update — called every 15 minutes.
    Fetches only the latest price bar and any new news from the past 24 h.
    """
    if _state["is_running"]:
        logger.warning("Pipeline already running — skipping this tick")
        return {"skipped": True}

    _state["is_running"] = True
    _state["last_run_at"] = datetime.now(timezone.utc)
    _state["last_run_status"] = "running"
    _state["run_count"] += 1
    logger.info(f"[Scheduler] Starting incremental pipeline run #{_state['run_count']}")

    results: dict = {}
    errors: list[str] = []

    try:
        # Prices: period "1d" gives just today's bar (fast, ~2 s for 50 tickers)
        try:
            results["prices"] = await run_price_ingestion(period="1d")
        except Exception as exc:
            logger.error(f"[Scheduler] Price ingestion error: {exc}")
            errors.append(f"prices: {exc}")
            results["prices"] = {"error": str(exc)}

        # News: only the past 2 days to stay within Finnhub free-tier rate limits
        try:
            results["news"] = await run_news_ingestion(days_back=2)
        except Exception as exc:
            logger.error(f"[Scheduler] News ingestion error: {exc}")
            errors.append(f"news: {exc}")
            results["news"] = {"error": str(exc)}

        # Embeddings: only processes articles that don't yet have chunks — always safe
        try:
            results["embeddings"] = await run_chunking_and_embedding()
        except Exception as exc:
            logger.error(f"[Scheduler] Embedding error: {exc}")
            errors.append(f"embeddings: {exc}")
            results["embeddings"] = {"error": str(exc)}

        _state["last_run_status"] = "partial" if errors else "success"
        logger.info(
            f"[Scheduler] Run #{_state['run_count']} complete — status: {_state['last_run_status']}"
        )

    except Exception as exc:
        logger.error(f"[Scheduler] Unexpected pipeline error: {exc}", exc_info=True)
        _state["last_run_status"] = "error"
        results["error"] = str(exc)

    finally:
        _state["is_running"] = False
        _state["last_run_results"] = results

    return results


# ── Scheduler lifecycle ────────────────────────────────────────────────────────

_scheduler: Optional[AsyncIOScheduler] = None
INTERVAL_MINUTES = 15


def create_scheduler() -> AsyncIOScheduler:
    """Build and configure the APScheduler instance."""
    scheduler = AsyncIOScheduler(timezone="UTC")

    scheduler.add_job(
        run_incremental_pipeline,
        trigger=IntervalTrigger(minutes=INTERVAL_MINUTES),
        id="incremental_pipeline",
        name="15-min incremental data pipeline",
        replace_existing=True,
        max_instances=1,       # Never run two instances in parallel
        misfire_grace_time=60, # If the server was busy, allow up to 60 s late start
    )

    return scheduler


async def start_scheduler() -> None:
    """Start the background scheduler and kick off an immediate first run."""
    global _scheduler

    _scheduler = create_scheduler()
    _scheduler.start()

    # Update next_run_at from the job itself
    _update_next_run()

    logger.info(
        f"[Scheduler] Started — pipeline will run every {INTERVAL_MINUTES} minutes. "
        f"Next run: {_state['next_run_at']}"
    )

    # Run once immediately on startup so data is fresh right away
    asyncio.create_task(run_incremental_pipeline())


async def stop_scheduler() -> None:
    """Gracefully shut down the scheduler."""
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("[Scheduler] Stopped")


def _update_next_run() -> None:
    """Sync next_run_at state from the live APScheduler job."""
    if _scheduler:
        job = _scheduler.get_job("incremental_pipeline")
        if job and job.next_run_time:
            _state["next_run_at"] = job.next_run_time


async def trigger_now() -> dict:
    """
    Manually trigger an incremental pipeline run immediately.
    Returns immediately if a run is already in progress.
    """
    if _state["is_running"]:
        return {"triggered": False, "reason": "A pipeline run is already in progress"}

    logger.info("[Scheduler] Manual trigger received")
    # Fire and forget — caller gets a fast ACK, result visible via /api/pipeline/status
    asyncio.create_task(run_incremental_pipeline())
    _update_next_run()
    return {"triggered": True, "message": "Pipeline started — check /api/pipeline/status for results"}
