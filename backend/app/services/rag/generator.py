"""Answer generator using Groq LLM with citations."""
import os
from typing import Optional
from datetime import datetime
import logging
import time

from groq import Groq

logger = logging.getLogger(__name__)

# Groq client (initialized lazily)
_client: Optional[Groq] = None


def get_groq_client() -> Groq:
    """Get or initialize the Groq client."""
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY environment variable is not set")
        _client = Groq(api_key=api_key)
    return _client


RAG_SYSTEM_PROMPT = """You are SignalSmith, a financial market intelligence assistant. Your job is to answer questions about stocks and market news based on the provided context.

RULES:
1. ONLY use information from the provided context to answer questions
2. ALWAYS cite your sources using [1], [2], etc. corresponding to the context numbers
3. If the context doesn't contain enough information, say so clearly
4. Be concise but comprehensive
5. For numerical data, be precise and include units
6. Never make up information not in the context

FORMAT:
- Start with a direct answer to the question
- Support claims with citations like [1], [2]
- Keep responses focused and under 300 words unless more detail is needed"""


async def generate_rag_answer(
    question: str,
    context: str,
    chunks: list[dict]
) -> dict:
    """
    Generate an answer using RAG with citations.
    
    Args:
        question: User's question
        context: Formatted context string from retriever
        chunks: Original chunk data for citation metadata
    
    Returns:
        Dict with 'answer', 'citations', and 'latency_ms'
    """
    start_time = time.time()
    
    client = get_groq_client()
    
    user_prompt = f"""Context:
{context}

Question: {question}

Answer the question based on the context above. Remember to cite sources using [1], [2], etc."""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": RAG_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1,  # Low temperature for factual responses
            max_tokens=1000
        )
        
        answer = response.choices[0].message.content
        
        # Extract citations used in the answer
        citations = extract_citations(answer, chunks)
        
        latency_ms = int((time.time() - start_time) * 1000)
        
        logger.info(f"Generated RAG answer in {latency_ms}ms with {len(citations)} citations")
        
        return {
            "answer": answer,
            "citations": citations,
            "latency_ms": latency_ms
        }
        
    except Exception as e:
        logger.error(f"Error generating RAG answer: {e}")
        raise


def extract_citations(answer: str, chunks: list[dict]) -> list[dict]:
    """
    Extract citation metadata for citations used in the answer.
    
    Args:
        answer: Generated answer text
        chunks: Original chunk data
    
    Returns:
        List of citation dicts with metadata
    """
    citations = []
    seen_indices = set()
    
    # Find all citation markers [1], [2], etc.
    import re
    citation_pattern = r'\[(\d+)\]'
    matches = re.findall(citation_pattern, answer)
    
    for match in matches:
        idx = int(match) - 1  # Convert to 0-indexed
        if idx < len(chunks) and idx not in seen_indices:
            chunk = chunks[idx]
            
            published_at = chunk.get("published_at")
            if isinstance(published_at, datetime):
                published_str = published_at.isoformat()
            else:
                published_str = str(published_at) if published_at else None
            
            citations.append({
                "index": int(match),
                "title": chunk.get("title", "Untitled"),
                "source": chunk.get("source", "Unknown"),
                "url": chunk.get("url", ""),
                "published_at": published_str
            })
            seen_indices.add(idx)
    
    return citations


async def generate_no_context_response(question: str) -> dict:
    """
    Generate a response when no relevant context is found.
    
    Args:
        question: User's question
    
    Returns:
        Dict with 'answer', empty 'citations', and 'latency_ms'
    """
    start_time = time.time()
    
    answer = (
        "I couldn't find any relevant news articles to answer your question. "
        "This might be because:\n"
        "- The topic isn't covered in recent news\n"
        "- Try rephrasing your question or asking about a specific stock ticker\n"
        "- For price data, try asking about specific metrics like 'What was NVDA's price yesterday?'"
    )
    
    latency_ms = int((time.time() - start_time) * 1000)
    
    return {
        "answer": answer,
        "citations": [],
        "latency_ms": latency_ms
    }
