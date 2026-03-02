"""Tests for API Pydantic models."""
import pytest
from datetime import datetime
from pydantic import ValidationError

from app.api.models import (
    QueryRequest,
    QueryResponse,
    Citation,
    HealthResponse,
    TopMover,
    DailyBriefResponse,
)


class TestQueryRequest:
    def test_valid_request(self):
        req = QueryRequest(question="What is AAPL?")
        assert req.question == "What is AAPL?"
        assert req.mode == "auto"

    def test_explicit_mode_rag(self):
        req = QueryRequest(question="What is AAPL?", mode="rag")
        assert req.mode == "rag"

    def test_explicit_mode_sql(self):
        req = QueryRequest(question="What is AAPL?", mode="sql")
        assert req.mode == "sql"

    def test_invalid_mode_raises(self):
        with pytest.raises(ValidationError):
            QueryRequest(question="What is AAPL?", mode="invalid")

    def test_too_short_question_raises(self):
        with pytest.raises(ValidationError):
            QueryRequest(question="AB")

    def test_too_long_question_raises(self):
        with pytest.raises(ValidationError):
            QueryRequest(question="A" * 501)


class TestCitation:
    def test_valid_citation(self):
        cit = Citation(
            index=1,
            title="Apple reports record earnings",
            source="Reuters",
            url="https://reuters.com/article/1",
            published_at=datetime(2025, 1, 15, 10, 30)
        )
        assert cit.index == 1
        assert cit.source == "Reuters"


class TestQueryResponse:
    def test_valid_response_no_citations(self):
        resp = QueryResponse(
            success=True,
            answer="AAPL closed at $200.",
            citations=[],
            latency_ms=450
        )
        assert resp.success is True
        assert resp.sql_query is None
        assert resp.data is None

    def test_sql_response_with_data(self):
        resp = QueryResponse(
            success=True,
            answer="Top gainers yesterday.",
            citations=[],
            sql_query="SELECT * FROM prices LIMIT 5",
            data=[{"ticker": "AAPL", "close": 200.0}],
            latency_ms=320
        )
        assert resp.sql_query is not None
        assert len(resp.data) == 1


class TestHealthResponse:
    def test_healthy_status(self):
        h = HealthResponse(status="healthy", database="connected")
        assert h.status == "healthy"
        assert h.version == "0.1.0"

    def test_degraded_status(self):
        h = HealthResponse(status="degraded", database="error: timeout")
        assert h.status == "degraded"


class TestTopMover:
    def test_valid_top_mover(self):
        m = TopMover(ticker="NVDA", close=875.50, change_pct=3.45, volume=42000000)
        assert m.ticker == "NVDA"
        assert m.change_pct == pytest.approx(3.45)


class TestDailyBriefResponse:
    def test_empty_brief(self):
        brief = DailyBriefResponse(
            success=True,
            date=datetime.now(),
            top_gainers=[],
            top_losers=[],
            headlines=[]
        )
        assert brief.success is True
        assert brief.top_gainers == []
