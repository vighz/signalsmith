"""Text chunking for RAG pipeline."""
import tiktoken
from typing import Generator
import logging

logger = logging.getLogger(__name__)

# Use cl100k_base tokenizer (same as GPT-4/GPT-3.5)
TOKENIZER = tiktoken.get_encoding("cl100k_base")

# Chunking parameters
DEFAULT_CHUNK_SIZE = 400  # Target tokens per chunk
DEFAULT_OVERLAP = 50  # Overlap tokens between chunks
MIN_CHUNK_SIZE = 100  # Minimum tokens for a valid chunk


def count_tokens(text: str) -> int:
    """Count tokens in text."""
    return len(TOKENIZER.encode(text))


def chunk_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_OVERLAP
) -> Generator[tuple[str, int], None, None]:
    """
    Split text into overlapping chunks.
    
    Args:
        text: Text to chunk
        chunk_size: Target tokens per chunk
        overlap: Overlap tokens between chunks
    
    Yields:
        Tuple of (chunk_text, token_count)
    """
    if not text or not text.strip():
        return
    
    # Clean the text
    text = text.strip()
    
    # Tokenize
    tokens = TOKENIZER.encode(text)
    total_tokens = len(tokens)
    
    if total_tokens <= chunk_size:
        # Text fits in one chunk
        yield text, total_tokens
        return
    
    # Calculate step size (chunk_size - overlap)
    step = chunk_size - overlap
    if step <= 0:
        step = chunk_size // 2
    
    start = 0
    chunk_index = 0
    
    while start < total_tokens:
        # Get token slice for this chunk
        end = min(start + chunk_size, total_tokens)
        chunk_tokens = tokens[start:end]
        
        # Decode back to text
        chunk_text = TOKENIZER.decode(chunk_tokens)
        token_count = len(chunk_tokens)
        
        # Only yield if chunk is meaningful
        if token_count >= MIN_CHUNK_SIZE or start + chunk_size >= total_tokens:
            yield chunk_text.strip(), token_count
        
        # Move to next chunk
        start += step
        chunk_index += 1
        
        # Safety limit
        if chunk_index > 100:
            logger.warning("Chunk limit reached, stopping")
            break


def chunk_article(
    title: str,
    content: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_OVERLAP
) -> list[dict]:
    """
    Chunk an article with title context.
    
    Args:
        title: Article title (prepended to first chunk)
        content: Article content
        chunk_size: Target tokens per chunk
        overlap: Overlap tokens between chunks
    
    Returns:
        List of chunk dicts with 'content', 'token_count', 'chunk_index'
    """
    chunks = []
    
    # Combine title with content for context
    full_text = f"{title}\n\n{content}" if title else content
    
    for idx, (chunk_content, token_count) in enumerate(chunk_text(full_text, chunk_size, overlap)):
        chunks.append({
            "content": chunk_content,
            "token_count": token_count,
            "chunk_index": idx
        })
    
    return chunks


def estimate_chunks(text: str, chunk_size: int = DEFAULT_CHUNK_SIZE) -> int:
    """
    Estimate number of chunks for a text without actually chunking.
    
    Args:
        text: Text to estimate
        chunk_size: Target chunk size
    
    Returns:
        Estimated number of chunks
    """
    token_count = count_tokens(text)
    if token_count <= chunk_size:
        return 1
    
    overlap = DEFAULT_OVERLAP
    step = chunk_size - overlap
    return max(1, (token_count - overlap) // step + 1)
