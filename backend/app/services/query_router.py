"""Query router - determines whether to use RAG or NL2SQL."""
import re
import logging
from typing import Literal, Optional

logger = logging.getLogger(__name__)

QueryMode = Literal["rag", "sql", "auto"]


# Assets/topics explicitly NOT in the database
OUT_OF_SCOPE_ASSETS = {
    "commodities": {
        "terms": ["gold", "silver", "platinum", "palladium", "copper", "oil", "crude oil",
                  "natural gas", "wheat", "corn", "coffee", "sugar", "cotton", "lumber",
                  "GLD", "SLV", "GC=F", "SI=F", "CL=F", "NG=F"],
        "suggestion": "I track 50 large-cap stocks (tech, finance, healthcare, consumer, energy). "
                      "For gold/commodity exposure, try gold miners like **Newmont (NEM)**, "
                      "**Barrick Gold (GOLD)**, or energy stocks like **XOM** or **CVX**."
    },
    "crypto": {
        "terms": ["bitcoin", "ethereum", "crypto", "cryptocurrency", "BTC", "ETH", "solana",
                  "dogecoin", "XRP", "ripple", "cardano", "binance", "coinbase", "COIN",
                  "blockchain", "defi", "nft", "web3"],
        "suggestion": "I don't track cryptocurrencies. For crypto-adjacent exposure, try "
                      "**Coinbase (COIN)** or fintech stocks like **V** or **MA**."
    },
    "forex": {
        "terms": ["forex", "currency", "dollar index", "DXY", "euro", "yen", "pound",
                  "USD/", "EUR/", "GBP/", "JPY/", "exchange rate", "fx"],
        "suggestion": "I don't track forex or currency pairs. For USD-sensitive plays, "
                      "consider multinational stocks like **AAPL**, **MSFT**, or **GOOGL**."
    },
    "bonds": {
        "terms": ["bond", "treasury", "T-bill", "yield", "10-year", "2-year", "fed funds",
                  "interest rate", "TIPS", "municipal bond", "TLT", "AGG"],
        "suggestion": "I don't track bonds or interest rates directly. For rate-sensitive stocks, "
                      "consider financials like **JPM**, **BAC**, or **GS**."
    },
}


def detect_out_of_scope(question: str) -> Optional[dict]:
    """
    Detect if a question is about assets or topics outside the database.

    Returns a dict with 'category' and 'suggestion', or None if in scope.
    """
    question_lower = question.lower()
    question_upper = question.upper()

    for category, config in OUT_OF_SCOPE_ASSETS.items():
        for term in config["terms"]:
            # Match whole words / phrases (case-insensitive)
            pattern = rf'\b{re.escape(term.lower())}\b'
            if re.search(pattern, question_lower) or term in question_upper:
                logger.info(f"Out-of-scope detected: category={category}, term={term!r}")
                return {"category": category, "suggestion": config["suggestion"]}

    return None


# Patterns that suggest SQL/data queries
SQL_PATTERNS = [
    r'\b(price|prices|close|open|high|low)\b',
    r'\b(volume|trading)\b',
    r'\b(top|biggest|largest|highest|lowest)\s+(gainer|loser|mover)',
    r'\b(compare|comparison)\b.*\b(stock|ticker|price)',
    r'\b(average|avg|mean|sum|total|count)\b',
    r'\b(yesterday|today|last\s+week|last\s+month|this\s+week)\b',
    r'\b(show|list|get)\s+me\b.*\b(data|prices|stocks)',
    r'\b(how\s+much|what\s+is|what\s+was)\b.*\b(price|close|worth)',
    r'\b(percent|percentage|%|change)\b',
    r'\b(gain|lost|drop|rise|fell|rose|up|down)\b.*\b(\d+|percent|%)',
    r'\bhistory\b',
    r'\bperformance\b',
]

# Patterns that suggest RAG/news queries
RAG_PATTERNS = [
    r'\b(news|article|headline|report|story)\b',
    r'\b(why|reason|because|due\s+to|caused\s+by)\b',
    r'\b(what\s+happened|what\'s\s+happening)\b',
    r'\b(announce|announced|announcement)\b',
    r'\b(earnings|revenue|profit|guidance|forecast)\b',
    r'\b(CEO|executive|management|board)\b',
    r'\b(merger|acquisition|deal|partnership)\b',
    r'\b(lawsuit|legal|regulatory|SEC|FDA)\b',
    r'\b(analyst|rating|upgrade|downgrade)\b',
    r'\b(sentiment|opinion|outlook|prediction)\b',
    r'\b(explain|tell\s+me\s+about|what\s+do\s+you\s+know)\b',
    r'\b(recent|latest|breaking)\b.*\b(news|update|development)',
]

# Known tickers (should match what's in the database)
KNOWN_TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "AMD", "INTC", "CRM",
    "JPM", "V", "MA", "BAC", "WFC", "GS", "MS", "AXP", "BLK", "C",
    "UNH", "JNJ", "PFE", "ABBV", "MRK", "LLY", "TMO", "ABT", "DHR", "BMY",
    "WMT", "PG", "KO", "PEP", "COST", "HD", "MCD", "NKE", "SBUX", "DIS",
    "XOM", "CVX", "COP", "BA", "CAT", "GE", "UNP", "HON", "LMT", "RTX",
]


def detect_query_type(question: str) -> str:
    """
    Detect whether a question should be handled by RAG or SQL.
    
    Args:
        question: User's question
    
    Returns:
        'rag' or 'sql'
    """
    question_lower = question.lower()
    
    sql_score = 0
    rag_score = 0
    
    # Check SQL patterns
    for pattern in SQL_PATTERNS:
        if re.search(pattern, question_lower):
            sql_score += 1
    
    # Check RAG patterns
    for pattern in RAG_PATTERNS:
        if re.search(pattern, question_lower):
            rag_score += 1
    
    # Check for ticker mentions (slightly favors SQL for data queries)
    tickers_found = extract_tickers(question)
    if tickers_found and sql_score > 0:
        sql_score += 0.5
    
    logger.info(f"Query analysis - SQL score: {sql_score}, RAG score: {rag_score}")
    
    # Decision logic
    if sql_score > rag_score:
        return "sql"
    elif rag_score > sql_score:
        return "rag"
    else:
        # Default to RAG for ambiguous cases (safer, provides context)
        return "rag"


def extract_tickers(question: str) -> list[str]:
    """
    Extract stock tickers mentioned in a question.
    
    Args:
        question: User's question
    
    Returns:
        List of tickers found
    """
    question_upper = question.upper()
    found = []
    
    for ticker in KNOWN_TICKERS:
        # Check for ticker as whole word or with $ prefix
        patterns = [
            rf'\b{ticker}\b',
            rf'\${ticker}\b',
        ]
        for pattern in patterns:
            if re.search(pattern, question_upper):
                if ticker not in found:
                    found.append(ticker)
                break
    
    return found


def determine_mode(question: str, requested_mode: str = "auto") -> str:
    """
    Determine the query mode to use.
    
    Args:
        question: User's question
        requested_mode: Mode requested by user ('auto', 'rag', or 'sql')
    
    Returns:
        Final mode to use ('rag' or 'sql')
    """
    if requested_mode in ("rag", "sql"):
        logger.info(f"Using explicitly requested mode: {requested_mode}")
        return requested_mode
    
    detected = detect_query_type(question)
    logger.info(f"Auto-detected query type: {detected}")
    return detected


def get_query_context(question: str) -> dict:
    """
    Extract context from a question for query optimization.
    
    Args:
        question: User's question
    
    Returns:
        Dict with 'tickers', 'mode', and other context
    """
    tickers = extract_tickers(question)
    mode = detect_query_type(question)
    
    # Try to extract time context
    time_context = None
    question_lower = question.lower()
    
    if "yesterday" in question_lower or "today" in question_lower:
        time_context = "1d"
    elif "last week" in question_lower or "this week" in question_lower:
        time_context = "7d"
    elif "last month" in question_lower or "this month" in question_lower:
        time_context = "30d"
    
    return {
        "tickers": tickers,
        "mode": mode,
        "time_context": time_context
    }
