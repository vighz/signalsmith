"""SQL guardrails for safe query execution."""
import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Allowed tables
ALLOWED_TABLES = {"prices", "news_articles"}

# Allowed columns by table
ALLOWED_COLUMNS = {
    "prices": {
        "id", "ticker", "date", "open", "high", "low", "close", 
        "volume", "change_pct", "created_at"
    },
    "news_articles": {
        "id", "source", "title", "url", "published_at", "tickers",
        "content", "summary", "created_at"
    }
}

# Dangerous SQL patterns (case-insensitive)
FORBIDDEN_PATTERNS = [
    r'\bINSERT\b',
    r'\bUPDATE\b',
    r'\bDELETE\b',
    r'\bDROP\b',
    r'\bTRUNCATE\b',
    r'\bALTER\b',
    r'\bCREATE\b',
    r'\bGRANT\b',
    r'\bREVOKE\b',
    r'\bEXEC\b',
    r'\bEXECUTE\b',
    r'\bUNION\b',  # Prevent UNION injection
    r'--',  # SQL comments (potential injection)
    r'/\*',  # Block comments
    r'\bINTO\b',  # SELECT INTO
    r'\bOUTFILE\b',
    r'\bLOAD_FILE\b',
    r'\bBENCHMARK\b',
    r'\bSLEEP\b',
    r';\s*\w',  # Multiple statements
]

# Maximum row limit
MAX_ROW_LIMIT = 100


class SQLValidationError(Exception):
    """Raised when SQL validation fails."""
    pass


def validate_sql(sql: str) -> tuple[bool, Optional[str]]:
    """
    Validate SQL query for safety.
    
    Args:
        sql: SQL query to validate
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not sql or not sql.strip():
        return False, "Empty SQL query"
    
    sql_upper = sql.upper().strip()
    
    # Must start with SELECT
    if not sql_upper.startswith("SELECT"):
        return False, "Only SELECT queries are allowed"
    
    # Check for forbidden patterns
    _pattern_labels = {
        r'\bINSERT\b': "INSERT statements are not allowed",
        r'\bUPDATE\b': "UPDATE statements are not allowed",
        r'\bDELETE\b': "DELETE statements are not allowed",
        r'\bDROP\b': "DROP statements are not allowed",
        r'\bTRUNCATE\b': "TRUNCATE statements are not allowed",
        r'\bALTER\b': "ALTER statements are not allowed",
        r'\bCREATE\b': "CREATE statements are not allowed",
        r'\bGRANT\b': "GRANT statements are not allowed",
        r'\bREVOKE\b': "REVOKE statements are not allowed",
        r'\bEXEC\b': "EXEC is not allowed",
        r'\bEXECUTE\b': "EXECUTE is not allowed",
        r'\bUNION\b': "UNION is not allowed — use WHERE ticker IN (...) to compare multiple stocks",
        r'--': "SQL comments are not allowed",
        r'/\*': "Block comments are not allowed",
        r'\bINTO\b': "INTO clauses are not allowed",
        r'\bOUTFILE\b': "OUTFILE is not allowed",
        r'\bLOAD_FILE\b': "LOAD_FILE is not allowed",
        r'\bBENCHMARK\b': "BENCHMARK is not allowed",
        r'\bSLEEP\b': "SLEEP is not allowed",
        r';\s*\w': "Multiple SQL statements are not allowed",
    }
    for pattern in FORBIDDEN_PATTERNS:
        if re.search(pattern, sql, re.IGNORECASE):
            label = _pattern_labels.get(pattern, "Forbidden SQL pattern detected")
            return False, label
    
    # Check for allowed tables only
    tables_in_query = extract_tables(sql)
    for table in tables_in_query:
        if table.lower() not in ALLOWED_TABLES:
            return False, f"Table '{table}' is not allowed. Allowed: {ALLOWED_TABLES}"
    
    logger.info(f"SQL validation passed for query: {sql[:50]}...")
    return True, None


def extract_tables(sql: str) -> set[str]:
    """
    Extract table names from SQL query.
    
    Args:
        sql: SQL query
    
    Returns:
        Set of table names
    """
    tables = set()
    
    # Match FROM table and JOIN table patterns
    from_pattern = r'\bFROM\s+([a-zA-Z_][a-zA-Z0-9_]*)'
    join_pattern = r'\bJOIN\s+([a-zA-Z_][a-zA-Z0-9_]*)'
    
    from_matches = re.findall(from_pattern, sql, re.IGNORECASE)
    join_matches = re.findall(join_pattern, sql, re.IGNORECASE)
    
    tables.update(from_matches)
    tables.update(join_matches)
    
    return tables


def ensure_limit(sql: str, max_limit: int = MAX_ROW_LIMIT) -> str:
    """
    Ensure SQL query has a LIMIT clause.
    
    Args:
        sql: SQL query
        max_limit: Maximum allowed limit
    
    Returns:
        SQL with LIMIT clause
    """
    sql = sql.strip().rstrip(';')
    sql_upper = sql.upper()
    
    # Check if LIMIT already exists
    limit_match = re.search(r'\bLIMIT\s+(\d+)', sql_upper)
    
    if limit_match:
        # Enforce maximum limit
        current_limit = int(limit_match.group(1))
        if current_limit > max_limit:
            # Replace with max limit
            sql = re.sub(
                r'\bLIMIT\s+\d+',
                f'LIMIT {max_limit}',
                sql,
                flags=re.IGNORECASE
            )
            logger.info(f"Reduced LIMIT from {current_limit} to {max_limit}")
    else:
        # Add LIMIT clause
        sql = f"{sql} LIMIT {max_limit}"
        logger.info(f"Added LIMIT {max_limit} to query")
    
    return sql


def sanitize_sql(sql: str) -> str:
    """
    Sanitize and prepare SQL for execution.
    
    Args:
        sql: Raw SQL query
    
    Returns:
        Sanitized SQL query
    
    Raises:
        SQLValidationError: If SQL fails validation
    """
    # Validate first
    is_valid, error = validate_sql(sql)
    if not is_valid:
        raise SQLValidationError(error)
    
    # Ensure limit
    sql = ensure_limit(sql)
    
    return sql


async def execute_safe_sql(db, sql: str) -> list[dict]:
    """
    Execute SQL query safely with validation.
    
    Args:
        db: Database connection
        sql: SQL query to execute
    
    Returns:
        Query results as list of dicts
    
    Raises:
        SQLValidationError: If SQL fails validation
    """
    # Sanitize the SQL
    safe_sql = sanitize_sql(sql)
    
    # Execute query
    rows = await db.fetch(safe_sql)
    
    # Convert to list of dicts
    results = []
    for row in rows:
        row_dict = dict(row)
        # Convert any non-serializable types
        for key, value in row_dict.items():
            if hasattr(value, 'isoformat'):
                row_dict[key] = value.isoformat()
            elif isinstance(value, (bytes, bytearray)):
                row_dict[key] = value.decode('utf-8', errors='replace')
        results.append(row_dict)
    
    logger.info(f"Executed SQL query, returned {len(results)} rows")
    return results
