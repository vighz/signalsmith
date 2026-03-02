"""Pydantic models for API request/response validation."""
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime


class ConversationMessage(BaseModel):
    """A single turn in the conversation history."""
    role: Literal["user", "assistant"]
    content: str = Field(..., max_length=2000)


class QueryRequest(BaseModel):
    """Request model for the main query endpoint."""
    question: str = Field(..., min_length=3, max_length=500)
    mode: Optional[str] = Field(default="auto", pattern="^(auto|rag|sql)$")
    conversation_history: list[ConversationMessage] = Field(default_factory=list, max_length=10)


class Citation(BaseModel):
    """Citation reference for RAG answers."""
    index: int
    title: str
    source: str
    url: str
    published_at: datetime


class QueryResponse(BaseModel):
    """Response model for the main query endpoint."""
    success: bool
    answer: str
    citations: list[Citation] = []
    sql_query: Optional[str] = None
    data: Optional[list[dict]] = None
    latency_ms: int


class ErrorResponse(BaseModel):
    """Error response model."""
    success: bool = False
    error: str
    suggestion: Optional[str] = None


class PriceData(BaseModel):
    """Price data model."""
    ticker: str
    date: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    change_pct: Optional[float] = None


class TopMover(BaseModel):
    """Top mover data model for daily brief."""
    ticker: str
    close: float
    change_pct: float
    volume: int


class DailyBriefResponse(BaseModel):
    """Response model for the daily brief endpoint."""
    success: bool
    date: datetime
    top_gainers: list[TopMover] = []
    top_losers: list[TopMover] = []
    headlines: list[dict] = []


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
    database: str
    version: str = "0.1.0"
