"""RAG retriever with hybrid search (vector + filters)."""
from typing import Optional
from datetime import datetime, timedelta
import logging

from app.db.connection import db
from app.services.rag.embeddings import embed_text

logger = logging.getLogger(__name__)


async def retrieve_chunks(
    query: str,
    tickers: Optional[list[str]] = None,
    days_back: Optional[int] = None,
    top_k: int = 5,
    min_similarity: float = 0.3
) -> list[dict]:
    """
    Retrieve relevant news chunks using hybrid search.
    
    Args:
        query: User's natural language question
        tickers: Optional list of stock tickers to filter by
        days_back: Optional number of days to limit search
        top_k: Number of chunks to retrieve (default 5)
        min_similarity: Minimum similarity threshold
    
    Returns:
        List of chunks with article metadata and similarity scores
    """
    # Generate query embedding
    query_embedding = embed_text(query)
    embedding_str = "[" + ",".join(str(x) for x in query_embedding) + "]"
    
    # Build the query based on filters
    if tickers and days_back:
        sql = """
            SELECT 
                nc.id,
                nc.content,
                nc.chunk_index,
                na.id as article_id,
                na.title,
                na.source,
                na.url,
                na.published_at,
                na.tickers,
                1 - (nc.embedding <=> $1::vector) as similarity
            FROM news_chunks nc
            JOIN news_articles na ON nc.article_id = na.id
            WHERE na.tickers && $2::text[]
              AND na.published_at >= NOW() - INTERVAL '%s days'
            ORDER BY nc.embedding <=> $1::vector
            LIMIT $3
        """ % days_back
        rows = await db.fetch(sql, embedding_str, tickers, top_k)
        
    elif tickers:
        sql = """
            SELECT 
                nc.id,
                nc.content,
                nc.chunk_index,
                na.id as article_id,
                na.title,
                na.source,
                na.url,
                na.published_at,
                na.tickers,
                1 - (nc.embedding <=> $1::vector) as similarity
            FROM news_chunks nc
            JOIN news_articles na ON nc.article_id = na.id
            WHERE na.tickers && $2::text[]
            ORDER BY nc.embedding <=> $1::vector
            LIMIT $3
        """
        rows = await db.fetch(sql, embedding_str, tickers, top_k)
        
    elif days_back:
        sql = """
            SELECT 
                nc.id,
                nc.content,
                nc.chunk_index,
                na.id as article_id,
                na.title,
                na.source,
                na.url,
                na.published_at,
                na.tickers,
                1 - (nc.embedding <=> $1::vector) as similarity
            FROM news_chunks nc
            JOIN news_articles na ON nc.article_id = na.id
            WHERE na.published_at >= NOW() - INTERVAL '%s days'
            ORDER BY nc.embedding <=> $1::vector
            LIMIT $2
        """ % days_back
        rows = await db.fetch(sql, embedding_str, top_k)
        
    else:
        sql = """
            SELECT 
                nc.id,
                nc.content,
                nc.chunk_index,
                na.id as article_id,
                na.title,
                na.source,
                na.url,
                na.published_at,
                na.tickers,
                1 - (nc.embedding <=> $1::vector) as similarity
            FROM news_chunks nc
            JOIN news_articles na ON nc.article_id = na.id
            ORDER BY nc.embedding <=> $1::vector
            LIMIT $2
        """
        rows = await db.fetch(sql, embedding_str, top_k)
    
    # Filter by minimum similarity and convert to dicts
    results = []
    for row in rows:
        if row["similarity"] >= min_similarity:
            results.append(dict(row))
    
    logger.info(f"Retrieved {len(results)} chunks for query (min_sim={min_similarity})")
    return results


def extract_tickers_from_query(query: str, known_tickers: list[str]) -> list[str]:
    """
    Extract ticker symbols mentioned in a query.
    
    Args:
        query: User's question
        known_tickers: List of valid tickers to match against
    
    Returns:
        List of matched tickers
    """
    query_upper = query.upper()
    found_tickers = []
    
    for ticker in known_tickers:
        # Check for exact word match (avoid partial matches like 'A' in 'WHAT')
        if f" {ticker} " in f" {query_upper} " or \
           f"${ticker}" in query_upper or \
           query_upper.startswith(f"{ticker} ") or \
           query_upper.endswith(f" {ticker}"):
            found_tickers.append(ticker)
    
    return found_tickers


def format_context_for_llm(chunks: list[dict]) -> str:
    """
    Format retrieved chunks into context string for LLM.
    
    Args:
        chunks: List of chunk dicts with metadata
    
    Returns:
        Formatted context string with citation markers
    """
    if not chunks:
        return "No relevant news articles found."
    
    context_parts = []
    for i, chunk in enumerate(chunks, 1):
        published = chunk.get("published_at", "Unknown date")
        if isinstance(published, datetime):
            published = published.strftime("%Y-%m-%d")
        
        context_parts.append(
            f"[{i}] Source: {chunk.get('source', 'Unknown')} | "
            f"Date: {published} | "
            f"Title: {chunk.get('title', 'Untitled')}\n"
            f"{chunk['content']}"
        )
    
    return "\n\n---\n\n".join(context_parts)
