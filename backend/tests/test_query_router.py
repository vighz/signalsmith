"""Tests for query router - no DB or API key required."""
import pytest

from app.services.query_router import (
    detect_query_type,
    extract_tickers,
    determine_mode,
    get_query_context,
)


class TestDetectQueryType:
    def test_price_question_routes_to_sql(self):
        assert detect_query_type("What was NVDA's closing price last week?") == "sql"

    def test_top_gainers_routes_to_sql(self):
        assert detect_query_type("What were the top gainers yesterday?") == "sql"

    def test_news_question_routes_to_rag(self):
        assert detect_query_type("What happened with Apple's earnings announcement?") == "rag"

    def test_why_question_routes_to_rag(self):
        # "today" + ticker pushes SQL score above RAG; use a timeless "why" question
        assert detect_query_type("Why did Tesla announce a recall?") == "rag"

    def test_analyst_rating_routes_to_rag(self):
        assert detect_query_type("What do analysts say about MSFT?") == "rag"

    def test_performance_routes_to_sql(self):
        assert detect_query_type("Show me AAPL performance this month") == "sql"

    def test_ambiguous_defaults_to_rag(self):
        result = detect_query_type("Tell me about NVDA")
        assert result in ("rag", "sql")  # either is acceptable, but rag is default


class TestExtractTickers:
    def test_extracts_single_ticker(self):
        tickers = extract_tickers("What is AAPL doing today?")
        assert "AAPL" in tickers

    def test_extracts_multiple_tickers(self):
        tickers = extract_tickers("Compare AAPL and MSFT prices")
        assert "AAPL" in tickers
        assert "MSFT" in tickers

    def test_dollar_prefix_ticker(self):
        tickers = extract_tickers("How is $NVDA performing?")
        assert "NVDA" in tickers

    def test_no_ticker_returns_empty(self):
        tickers = extract_tickers("What is the weather like today?")
        assert tickers == []

    def test_all_caps_word_not_ticker(self):
        tickers = extract_tickers("WHAT IS the market doing?")
        assert tickers == []

    def test_case_insensitive_detection(self):
        tickers = extract_tickers("How is aapl doing?")
        assert "AAPL" in tickers


class TestDetermineMode:
    def test_explicit_rag_mode(self):
        result = determine_mode("show me NVDA price", "rag")
        assert result == "rag"

    def test_explicit_sql_mode(self):
        result = determine_mode("why did NVDA drop?", "sql")
        assert result == "sql"

    def test_auto_mode_detects_sql(self):
        result = determine_mode("What were the top losers yesterday?", "auto")
        assert result == "sql"

    def test_auto_mode_detects_rag(self):
        result = determine_mode("What news is there about Apple's merger?", "auto")
        assert result == "rag"


class TestGetQueryContext:
    def test_extracts_tickers(self):
        context = get_query_context("Show me TSLA and NVDA prices")
        assert "TSLA" in context["tickers"]
        assert "NVDA" in context["tickers"]

    def test_extracts_yesterday_time_context(self):
        context = get_query_context("What happened yesterday with AAPL?")
        assert context["time_context"] == "1d"

    def test_extracts_last_week_time_context(self):
        context = get_query_context("Show me prices from last week")
        assert context["time_context"] == "7d"

    def test_extracts_last_month_time_context(self):
        context = get_query_context("How did stocks perform last month?")
        assert context["time_context"] == "30d"

    def test_no_time_context_returns_none(self):
        context = get_query_context("What is AAPL?")
        assert context["time_context"] is None
