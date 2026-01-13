"""Price data ingestion pipeline using yfinance."""
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional
import logging

from app.db.connection import db

logger = logging.getLogger(__name__)

# Top 50 tickers by market cap (diversified sectors)
TOP_TICKERS = [
    # Tech
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "AMD", "INTC", "CRM",
    # Finance
    "JPM", "V", "MA", "BAC", "WFC", "GS", "MS", "AXP", "BLK", "C",
    # Healthcare
    "UNH", "JNJ", "PFE", "ABBV", "MRK", "LLY", "TMO", "ABT", "DHR", "BMY",
    # Consumer
    "WMT", "PG", "KO", "PEP", "COST", "HD", "MCD", "NKE", "SBUX", "DIS",
    # Energy & Industrial
    "XOM", "CVX", "COP", "BA", "CAT", "GE", "UNP", "HON", "LMT", "RTX",
]


async def fetch_and_store_prices(
    tickers: Optional[list[str]] = None,
    period: str = "1mo"
) -> dict:
    """
    Fetch price data from yfinance and store in database.
    
    Args:
        tickers: List of ticker symbols (defaults to TOP_TICKERS)
        period: Time period to fetch (1d, 5d, 1mo, 3mo, 6mo, 1y)
    
    Returns:
        Dict with success count and errors
    """
    tickers = tickers or TOP_TICKERS
    results = {"success": 0, "errors": [], "tickers_processed": []}
    
    logger.info(f"Fetching prices for {len(tickers)} tickers, period={period}")
    
    for ticker in tickers:
        try:
            df = fetch_ticker_prices(ticker, period)
            if df is not None and not df.empty:
                await store_prices(ticker, df)
                results["success"] += 1
                results["tickers_processed"].append(ticker)
                logger.info(f"Stored {len(df)} rows for {ticker}")
            else:
                results["errors"].append(f"{ticker}: No data returned")
        except Exception as e:
            error_msg = f"{ticker}: {str(e)}"
            results["errors"].append(error_msg)
            logger.error(error_msg)
    
    logger.info(f"Price ingestion complete: {results['success']} success, {len(results['errors'])} errors")
    return results


def fetch_ticker_prices(ticker: str, period: str = "1mo") -> Optional[pd.DataFrame]:
    """
    Fetch historical prices for a single ticker.
    
    Args:
        ticker: Stock ticker symbol
        period: Time period (1d, 5d, 1mo, 3mo, 6mo, 1y)
    
    Returns:
        DataFrame with OHLCV data and change_pct, or None if failed
    """
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period)
        
        if df.empty:
            return None
        
        # Reset index to get date as column
        df = df.reset_index()
        
        # Rename columns to match our schema
        df = df.rename(columns={
            "Date": "date",
            "Open": "open",
            "High": "high",
            "Low": "low",
            "Close": "close",
            "Volume": "volume"
        })
        
        # Keep only needed columns
        df = df[["date", "open", "high", "low", "close", "volume"]]
        
        # Convert date to date only (remove time component)
        df["date"] = pd.to_datetime(df["date"]).dt.date
        
        # Calculate daily change percentage
        df["change_pct"] = df["close"].pct_change() * 100
        
        # First row will have NaN change_pct, set to 0
        df["change_pct"] = df["change_pct"].fillna(0)
        
        # Round values
        df["change_pct"] = df["change_pct"].round(4)
        df["open"] = df["open"].round(4)
        df["high"] = df["high"].round(4)
        df["low"] = df["low"].round(4)
        df["close"] = df["close"].round(4)
        
        return df
        
    except Exception as e:
        logger.error(f"Error fetching {ticker}: {e}")
        return None


async def store_prices(ticker: str, df: pd.DataFrame) -> int:
    """
    Store price data in the database using upsert.
    
    Args:
        ticker: Stock ticker symbol
        df: DataFrame with price data
    
    Returns:
        Number of rows stored
    """
    query = """
        INSERT INTO prices (ticker, date, open, high, low, close, volume, change_pct)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
        ON CONFLICT (ticker, date) 
        DO UPDATE SET
            open = EXCLUDED.open,
            high = EXCLUDED.high,
            low = EXCLUDED.low,
            close = EXCLUDED.close,
            volume = EXCLUDED.volume,
            change_pct = EXCLUDED.change_pct
    """
    
    # Convert DataFrame rows to list of tuples
    records = [
        (
            ticker,
            row["date"],
            float(row["open"]),
            float(row["high"]),
            float(row["low"]),
            float(row["close"]),
            int(row["volume"]),
            float(row["change_pct"])
        )
        for _, row in df.iterrows()
    ]
    
    await db.executemany(query, records)
    return len(records)


async def get_latest_prices(ticker: str, days: int = 7) -> list[dict]:
    """
    Get latest price data for a ticker.
    
    Args:
        ticker: Stock ticker symbol
        days: Number of days to fetch
    
    Returns:
        List of price records
    """
    query = """
        SELECT date, open, high, low, close, volume, change_pct
        FROM prices
        WHERE ticker = $1
        ORDER BY date DESC
        LIMIT $2
    """
    rows = await db.fetch(query, ticker, days)
    return [dict(row) for row in rows]


async def get_top_movers(
    date: Optional[datetime] = None,
    limit: int = 10,
    direction: str = "both"
) -> dict:
    """
    Get top gaining and losing stocks.
    
    Args:
        date: Date to check (defaults to most recent)
        limit: Number of results per direction
        direction: 'gainers', 'losers', or 'both'
    
    Returns:
        Dict with 'gainers' and/or 'losers' lists
    """
    # Get the most recent date with data if not specified
    if date is None:
        date_row = await db.fetchrow("SELECT MAX(date) as max_date FROM prices")
        if not date_row or not date_row["max_date"]:
            return {"gainers": [], "losers": []}
        date = date_row["max_date"]
    
    result = {}
    
    if direction in ("gainers", "both"):
        gainers_query = """
            SELECT ticker, close, change_pct, volume
            FROM prices
            WHERE date = $1 AND change_pct > 0
            ORDER BY change_pct DESC
            LIMIT $2
        """
        gainers = await db.fetch(gainers_query, date, limit)
        result["gainers"] = [dict(row) for row in gainers]
    
    if direction in ("losers", "both"):
        losers_query = """
            SELECT ticker, close, change_pct, volume
            FROM prices
            WHERE date = $1 AND change_pct < 0
            ORDER BY change_pct ASC
            LIMIT $2
        """
        losers = await db.fetch(losers_query, date, limit)
        result["losers"] = [dict(row) for row in losers]
    
    return result
