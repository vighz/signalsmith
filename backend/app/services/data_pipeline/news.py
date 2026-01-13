"""News data ingestion pipeline using Finnhub."""
import finnhub
import os
from datetime import datetime, timedelta
from typing import Optional
import logging

from app.db.connection import db

logger = logging.getLogger(__name__)


def get_finnhub_client() -> finnhub.Client:
    """Get Finnhub API client."""
    api_key = os.getenv("FINNHUB_API_KEY")
    if not api_key:
        raise ValueError("FINNHUB_API_KEY environment variable is not set")
    return finnhub.Client(api_key=api_key)


async def fetch_and_store_news(
    tickers: list[str],
    days_back: int = 7
) -> dict:
    """
    Fetch news articles from Finnhub and store in database.
    
    Args:
        tickers: List of ticker symbols to fetch news for
        days_back: Number of days of historical news to fetch
    
    Returns:
        Dict with success count and errors
    """
    results = {"articles_stored": 0, "errors": [], "tickers_processed": []}
    
    client = get_finnhub_client()
    
    # Calculate date range
    to_date = datetime.now()
    from_date = to_date - timedelta(days=days_back)
    
    from_str = from_date.strftime("%Y-%m-%d")
    to_str = to_date.strftime("%Y-%m-%d")
    
    logger.info(f"Fetching news for {len(tickers)} tickers from {from_str} to {to_str}")
    
    for ticker in tickers:
        try:
            news_items = client.company_news(ticker, _from=from_str, to=to_str)
            
            if news_items:
                stored_count = await store_news_articles(ticker, news_items)
                results["articles_stored"] += stored_count
                results["tickers_processed"].append(ticker)
                logger.info(f"Stored {stored_count} articles for {ticker}")
            else:
                logger.info(f"No news found for {ticker}")
                
        except Exception as e:
            error_msg = f"{ticker}: {str(e)}"
            results["errors"].append(error_msg)
            logger.error(error_msg)
    
    logger.info(f"News ingestion complete: {results['articles_stored']} articles stored")
    return results


async def store_news_articles(ticker: str, news_items: list[dict]) -> int:
    """
    Store news articles in the database.
    
    Args:
        ticker: Primary ticker the news relates to
        news_items: List of news items from Finnhub
    
    Returns:
        Number of articles stored
    """
    stored_count = 0
    
    for item in news_items:
        try:
            # Check if article already exists (by URL)
            existing = await db.fetchrow(
                "SELECT id FROM news_articles WHERE url = $1",
                item.get("url", "")
            )
            
            if existing:
                # Update tickers array if ticker not already present
                await db.execute(
                    """
                    UPDATE news_articles 
                    SET tickers = array_append(
                        CASE 
                            WHEN NOT ($2 = ANY(tickers)) THEN tickers 
                            ELSE tickers 
                        END, 
                        CASE 
                            WHEN NOT ($2 = ANY(tickers)) THEN $2 
                            ELSE NULL 
                        END
                    )
                    WHERE id = $1 AND NOT ($2 = ANY(tickers))
                    """,
                    existing["id"],
                    ticker
                )
                continue
            
            # Parse published timestamp
            published_at = None
            if item.get("datetime"):
                published_at = datetime.fromtimestamp(item["datetime"])
            
            # Insert new article
            await db.execute(
                """
                INSERT INTO news_articles (source, title, url, published_at, tickers, content, summary)
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                """,
                item.get("source", "Finnhub"),
                item.get("headline", ""),
                item.get("url", ""),
                published_at,
                [ticker],  # Start with the ticker we searched for
                item.get("summary", ""),  # Finnhub provides summary in this field
                None  # No LLM summary yet
            )
            stored_count += 1
            
        except Exception as e:
            logger.error(f"Error storing article: {e}")
            continue
    
    return stored_count


async def get_recent_news(
    ticker: Optional[str] = None,
    days: int = 7,
    limit: int = 20
) -> list[dict]:
    """
    Get recent news articles.
    
    Args:
        ticker: Optional ticker to filter by
        days: Number of days to look back
        limit: Maximum number of articles
    
    Returns:
        List of news article records
    """
    if ticker:
        query = """
            SELECT id, source, title, url, published_at, tickers, 
                   LEFT(content, 500) as content_preview
            FROM news_articles
            WHERE $1 = ANY(tickers)
              AND published_at >= NOW() - INTERVAL '%s days'
            ORDER BY published_at DESC
            LIMIT $2
        """
        # Note: Using string formatting for interval since asyncpg doesn't support it
        query = query % days
        rows = await db.fetch(query, ticker, limit)
    else:
        query = """
            SELECT id, source, title, url, published_at, tickers,
                   LEFT(content, 500) as content_preview
            FROM news_articles
            WHERE published_at >= NOW() - INTERVAL '%s days'
            ORDER BY published_at DESC
            LIMIT $1
        """
        query = query % days
        rows = await db.fetch(query, limit)
    
    return [dict(row) for row in rows]


async def get_article_by_id(article_id: int) -> Optional[dict]:
    """
    Get a single article by ID with full content.
    
    Args:
        article_id: Article ID
    
    Returns:
        Article record or None
    """
    row = await db.fetchrow(
        """
        SELECT id, source, title, url, published_at, tickers, content, summary
        FROM news_articles
        WHERE id = $1
        """,
        article_id
    )
    return dict(row) if row else None


async def get_articles_without_chunks() -> list[dict]:
    """
    Get articles that haven't been chunked yet.
    
    Returns:
        List of article records needing chunking
    """
    rows = await db.fetch(
        """
        SELECT na.id, na.title, na.content, na.tickers
        FROM news_articles na
        LEFT JOIN news_chunks nc ON na.id = nc.article_id
        WHERE nc.id IS NULL
          AND na.content IS NOT NULL
          AND LENGTH(na.content) > 100
        ORDER BY na.published_at DESC
        """
    )
    return [dict(row) for row in rows]
