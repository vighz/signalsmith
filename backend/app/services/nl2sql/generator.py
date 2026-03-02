"""NL2SQL generator using Groq LLM with schema injection."""
import os
from typing import Optional
import logging
import time
import re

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


# Simplified schema for LLM (reduces tokens, focuses on safe patterns)
SCHEMA_PROMPT = """DATABASE SCHEMA:

Table: prices
- ticker VARCHAR(10): Stock symbol (e.g., 'NVDA', 'AAPL', 'MSFT')
- date DATE: Trading date
- open DECIMAL: Opening price
- high DECIMAL: Daily high price
- low DECIMAL: Daily low price  
- close DECIMAL: Closing price
- volume BIGINT: Trading volume
- change_pct DECIMAL: Daily percentage change (pre-calculated)

AVAILABLE TICKERS (top 50 by market cap):
Tech: AAPL, MSFT, GOOGL, AMZN, NVDA, META, TSLA, AMD, INTC, CRM
Finance: JPM, V, MA, BAC, WFC, GS, MS, AXP, BLK, C
Healthcare: UNH, JNJ, PFE, ABBV, MRK, LLY, TMO, ABT, DHR, BMY
Consumer: WMT, PG, KO, PEP, COST, HD, MCD, NKE, SBUX, DIS
Energy/Industrial: XOM, CVX, COP, BA, CAT, GE, UNP, HON, LMT, RTX"""


SQL_SYSTEM_PROMPT = f"""You are a SQL query generator for a financial database. Generate PostgreSQL queries based on natural language questions.

{SCHEMA_PROMPT}

RULES:
1. ONLY generate SELECT statements - never INSERT, UPDATE, DELETE, DROP, etc.
2. ALWAYS include LIMIT clause (max 100 rows)
3. Use change_pct for "biggest movers", "gainers", "losers" questions
4. For "yesterday" or "today": date = (SELECT MAX(date) FROM prices)
5. For "last week": date >= (SELECT MAX(date) - INTERVAL '7 days' FROM prices)
6. For "last month": date >= (SELECT MAX(date) - INTERVAL '30 days' FROM prices)
7. Order by date DESC for time series queries
8. Use ABS(change_pct) for "biggest movers" (gains or losses)
9. NEVER use UNION - for comparing multiple tickers always use WHERE ticker IN ('X', 'Y')
10. NEVER query tickers not in the AVAILABLE TICKERS list above

EXAMPLES:

Q: "Show me NVDA's price history for the last week"
SQL: SELECT date, open, high, low, close, volume, change_pct FROM prices WHERE ticker = 'NVDA' AND date >= (SELECT MAX(date) - INTERVAL '7 days' FROM prices) ORDER BY date DESC LIMIT 100

Q: "What were the top gainers yesterday?"
SQL: SELECT ticker, close, change_pct, volume FROM prices WHERE date = (SELECT MAX(date) FROM prices) AND change_pct > 0 ORDER BY change_pct DESC LIMIT 10

Q: "Which stocks dropped the most today?"
SQL: SELECT ticker, close, change_pct, volume FROM prices WHERE date = (SELECT MAX(date) FROM prices) AND change_pct < 0 ORDER BY change_pct ASC LIMIT 10

Q: "Compare AAPL and MSFT prices last week"
SQL: SELECT ticker, date, close, change_pct FROM prices WHERE ticker IN ('AAPL', 'MSFT') AND date >= (SELECT MAX(date) - INTERVAL '7 days' FROM prices) ORDER BY ticker, date DESC LIMIT 100

Q: "Compare XOM and CVX performance"
SQL: SELECT ticker, date, close, change_pct FROM prices WHERE ticker IN ('XOM', 'CVX') AND date >= (SELECT MAX(date) - INTERVAL '7 days' FROM prices) ORDER BY ticker, date DESC LIMIT 100

Q: "What's the average volume for TSLA?"
SQL: SELECT ticker, AVG(volume) as avg_volume, AVG(close) as avg_close FROM prices WHERE ticker = 'TSLA' GROUP BY ticker LIMIT 1

OUTPUT FORMAT:
Return ONLY the SQL query, nothing else. No explanation, no markdown, just the raw SQL."""


async def generate_sql(question: str, conversation_history: list[dict] | None = None) -> dict:
    """
    Generate SQL query from natural language question.
    
    Args:
        question: User's natural language question
        conversation_history: Optional prior conversation turns for context
    
    Returns:
        Dict with 'sql', 'latency_ms', and 'success'
    """
    start_time = time.time()
    
    client = get_groq_client()

    # Build messages: system + recent history (user/assistant only) + current question
    messages: list[dict] = [{"role": "system", "content": SQL_SYSTEM_PROMPT}]
    if conversation_history:
        for turn in conversation_history[-4:]:  # Last 2 exchanges for context
            messages.append({"role": turn["role"], "content": turn["content"]})
    messages.append({"role": "user", "content": f"Generate SQL for: {question}"})
    
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            temperature=0,  # Deterministic for SQL generation
            max_tokens=500
        )
        
        sql = response.choices[0].message.content.strip()
        
        # Clean up the SQL (remove markdown if present)
        sql = clean_sql(sql)
        
        latency_ms = int((time.time() - start_time) * 1000)
        
        logger.info(f"Generated SQL in {latency_ms}ms: {sql[:100]}...")
        
        return {
            "sql": sql,
            "latency_ms": latency_ms,
            "success": True
        }
        
    except Exception as e:
        logger.error(f"Error generating SQL: {e}")
        return {
            "sql": None,
            "latency_ms": int((time.time() - start_time) * 1000),
            "success": False,
            "error": str(e)
        }


def clean_sql(sql: str) -> str:
    """
    Clean up SQL response from LLM.
    
    Args:
        sql: Raw SQL from LLM
    
    Returns:
        Cleaned SQL string
    """
    # Remove markdown code blocks if present
    sql = re.sub(r'```sql\s*', '', sql)
    sql = re.sub(r'```\s*', '', sql)
    
    # Remove any leading/trailing whitespace
    sql = sql.strip()
    
    # Remove any trailing semicolons (we'll add one if needed)
    sql = sql.rstrip(';')
    
    return sql


async def generate_sql_summary(question: str, data: list[dict]) -> str:
    """
    Generate a natural language summary of SQL query results.
    
    Args:
        question: Original question
        data: Query results
    
    Returns:
        Natural language summary
    """
    if not data:
        return "The query returned no results."
    
    client = get_groq_client()
    
    # Truncate data for prompt if too large
    data_str = str(data[:20])  # Limit to first 20 rows
    if len(data) > 20:
        data_str += f"\n... and {len(data) - 20} more rows"
    
    prompt = f"""Summarize this financial data in 2-3 sentences.

Question: {question}
Data: {data_str}

Be specific with numbers and percentages. Keep it brief."""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=200
        )
        
        return response.choices[0].message.content.strip()
        
    except Exception as e:
        logger.error(f"Error generating SQL summary: {e}")
        return f"Query returned {len(data)} rows."
