"""Embedding generation using BGE-small-en-v1.5."""
from sentence_transformers import SentenceTransformer
from typing import Optional
import logging
import numpy as np

from app.db.connection import db

logger = logging.getLogger(__name__)

# Model configuration
MODEL_NAME = "BAAI/bge-small-en-v1.5"
EMBEDDING_DIM = 384

# Global model instance (loaded lazily)
_model: Optional[SentenceTransformer] = None


def get_model() -> SentenceTransformer:
    """Get or initialize the embedding model."""
    global _model
    if _model is None:
        logger.info(f"Loading embedding model: {MODEL_NAME}")
        _model = SentenceTransformer(MODEL_NAME)
        logger.info("Embedding model loaded successfully")
    return _model


def embed_text(text: str) -> list[float]:
    """
    Generate embedding for a single text.
    
    Args:
        text: Text to embed
    
    Returns:
        List of floats (384 dimensions)
    """
    model = get_model()
    embedding = model.encode(text, normalize_embeddings=True)
    return embedding.tolist()


def embed_batch(texts: list[str], batch_size: int = 32) -> list[list[float]]:
    """
    Generate embeddings for multiple texts.
    
    Args:
        texts: List of texts to embed
        batch_size: Batch size for processing
    
    Returns:
        List of embeddings (each 384 dimensions)
    """
    model = get_model()
    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        batch_size=batch_size,
        show_progress_bar=len(texts) > 10
    )
    return embeddings.tolist()


async def embed_and_store_chunks(article_id: int, chunks: list[dict]) -> int:
    """
    Generate embeddings for chunks and store in database.
    
    Args:
        article_id: ID of the parent article
        chunks: List of chunk dicts with 'content', 'token_count', 'chunk_index'
    
    Returns:
        Number of chunks stored
    """
    if not chunks:
        return 0
    
    # Generate embeddings for all chunks
    texts = [chunk["content"] for chunk in chunks]
    embeddings = embed_batch(texts)
    
    # Prepare records for insertion
    records = []
    for chunk, embedding in zip(chunks, embeddings):
        # Convert embedding to string format for pgvector
        embedding_str = "[" + ",".join(str(x) for x in embedding) + "]"
        records.append((
            article_id,
            chunk["chunk_index"],
            chunk["content"],
            chunk["token_count"],
            embedding_str
        ))
    
    # Insert chunks with embeddings
    query = """
        INSERT INTO news_chunks (article_id, chunk_index, content, token_count, embedding)
        VALUES ($1, $2, $3, $4, $5::vector)
    """
    await db.executemany(query, records)
    
    logger.info(f"Stored {len(records)} chunks for article {article_id}")
    return len(records)


async def search_similar_chunks(
    query_text: str,
    ticker: Optional[str] = None,
    limit: int = 5
) -> list[dict]:
    """
    Search for similar chunks using vector similarity.
    
    Args:
        query_text: Query text to search for
        ticker: Optional ticker to filter by
        limit: Maximum number of results
    
    Returns:
        List of similar chunks with article metadata
    """
    # Generate query embedding
    query_embedding = embed_text(query_text)
    embedding_str = "[" + ",".join(str(x) for x in query_embedding) + "]"
    
    if ticker:
        query = """
            SELECT 
                nc.id,
                nc.content,
                nc.chunk_index,
                na.id as article_id,
                na.title,
                na.source,
                na.url,
                na.published_at,
                1 - (nc.embedding <=> $1::vector) as similarity
            FROM news_chunks nc
            JOIN news_articles na ON nc.article_id = na.id
            WHERE $2 = ANY(na.tickers)
            ORDER BY nc.embedding <=> $1::vector
            LIMIT $3
        """
        rows = await db.fetch(query, embedding_str, ticker, limit)
    else:
        query = """
            SELECT 
                nc.id,
                nc.content,
                nc.chunk_index,
                na.id as article_id,
                na.title,
                na.source,
                na.url,
                na.published_at,
                1 - (nc.embedding <=> $1::vector) as similarity
            FROM news_chunks nc
            JOIN news_articles na ON nc.article_id = na.id
            ORDER BY nc.embedding <=> $1::vector
            LIMIT $2
        """
        rows = await db.fetch(query, embedding_str, limit)
    
    return [dict(row) for row in rows]
