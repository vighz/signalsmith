"""Data pipeline runner - orchestrates price, news, and embedding ingestion."""
import asyncio
import logging
from typing import Optional

from app.db.connection import db
from app.services.data_pipeline.prices import fetch_and_store_prices, TOP_TICKERS
from app.services.data_pipeline.news import fetch_and_store_news, get_articles_without_chunks
from app.services.data_pipeline.chunker import chunk_article
from app.services.rag.embeddings import embed_and_store_chunks

logger = logging.getLogger(__name__)


async def run_price_ingestion(
    tickers: Optional[list[str]] = None,
    period: str = "1mo"
) -> dict:
    """
    Run the price ingestion pipeline.
    
    Args:
        tickers: List of tickers (defaults to TOP_TICKERS)
        period: Time period to fetch
    
    Returns:
        Results dict
    """
    logger.info("Starting price ingestion...")
    results = await fetch_and_store_prices(tickers or TOP_TICKERS, period)
    logger.info(f"Price ingestion complete: {results['success']} tickers processed")
    return results


async def run_news_ingestion(
    tickers: Optional[list[str]] = None,
    days_back: int = 7
) -> dict:
    """
    Run the news ingestion pipeline.
    
    Args:
        tickers: List of tickers (defaults to TOP_TICKERS)
        days_back: Days of news to fetch
    
    Returns:
        Results dict
    """
    logger.info("Starting news ingestion...")
    results = await fetch_and_store_news(tickers or TOP_TICKERS[:20], days_back)
    logger.info(f"News ingestion complete: {results['articles_stored']} articles stored")
    return results


async def run_chunking_and_embedding() -> dict:
    """
    Process articles that haven't been chunked yet.
    
    Returns:
        Results dict
    """
    logger.info("Starting chunking and embedding...")
    results = {"articles_processed": 0, "chunks_created": 0, "errors": []}
    
    # Get articles needing chunking
    articles = await get_articles_without_chunks()
    logger.info(f"Found {len(articles)} articles to process")
    
    for article in articles:
        try:
            # Skip if no content
            if not article.get("content"):
                continue
            
            # Chunk the article
            chunks = chunk_article(
                title=article.get("title", ""),
                content=article["content"]
            )
            
            if chunks:
                # Embed and store chunks
                stored = await embed_and_store_chunks(article["id"], chunks)
                results["chunks_created"] += stored
                results["articles_processed"] += 1
                logger.info(f"Processed article {article['id']}: {stored} chunks")
                
        except Exception as e:
            error_msg = f"Article {article['id']}: {str(e)}"
            results["errors"].append(error_msg)
            logger.error(error_msg)
    
    logger.info(f"Chunking complete: {results['articles_processed']} articles, {results['chunks_created']} chunks")
    return results


async def run_full_pipeline(
    tickers: Optional[list[str]] = None,
    price_period: str = "1mo",
    news_days: int = 7
) -> dict:
    """
    Run the complete data pipeline.
    
    Args:
        tickers: List of tickers to process
        price_period: Price history period
        news_days: Days of news to fetch
    
    Returns:
        Combined results dict
    """
    logger.info("=" * 50)
    logger.info("Starting full data pipeline")
    logger.info("=" * 50)
    
    results = {
        "prices": None,
        "news": None,
        "embeddings": None
    }
    
    # Run price ingestion
    try:
        results["prices"] = await run_price_ingestion(tickers, price_period)
    except Exception as e:
        logger.error(f"Price ingestion failed: {e}")
        results["prices"] = {"error": str(e)}
    
    # Run news ingestion
    try:
        results["news"] = await run_news_ingestion(tickers, news_days)
    except Exception as e:
        logger.error(f"News ingestion failed: {e}")
        results["news"] = {"error": str(e)}
    
    # Run chunking and embedding
    try:
        results["embeddings"] = await run_chunking_and_embedding()
    except Exception as e:
        logger.error(f"Embedding pipeline failed: {e}")
        results["embeddings"] = {"error": str(e)}
    
    logger.info("=" * 50)
    logger.info("Pipeline complete!")
    logger.info("=" * 50)
    
    return results


async def main():
    """Main entry point for CLI execution."""
    import argparse
    from dotenv import load_dotenv
    
    load_dotenv()
    
    parser = argparse.ArgumentParser(description="SignalSmith Data Pipeline")
    parser.add_argument(
        "--mode",
        choices=["prices", "news", "embed", "all"],
        default="all",
        help="Pipeline mode to run"
    )
    parser.add_argument(
        "--tickers",
        type=str,
        help="Comma-separated list of tickers (default: TOP_TICKERS)"
    )
    parser.add_argument(
        "--period",
        type=str,
        default="1mo",
        help="Price period (1d, 5d, 1mo, 3mo, 6mo, 1y)"
    )
    parser.add_argument(
        "--days",
        type=int,
        default=7,
        help="Days of news to fetch"
    )
    
    args = parser.parse_args()
    
    # Parse tickers
    tickers = None
    if args.tickers:
        tickers = [t.strip().upper() for t in args.tickers.split(",")]
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    # Connect to database
    await db.connect()
    
    try:
        if args.mode == "prices":
            await run_price_ingestion(tickers, args.period)
        elif args.mode == "news":
            await run_news_ingestion(tickers, args.days)
        elif args.mode == "embed":
            await run_chunking_and_embedding()
        else:
            await run_full_pipeline(tickers, args.period, args.days)
    finally:
        await db.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
