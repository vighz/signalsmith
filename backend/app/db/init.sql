-- SignalSmith Database Schema
-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- ============================================
-- PRICES TABLE
-- Daily stock price data for analytics
-- ============================================
CREATE TABLE prices (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(10) NOT NULL,
    date DATE NOT NULL,
    open DECIMAL(12,4),
    high DECIMAL(12,4),
    low DECIMAL(12,4),
    close DECIMAL(12,4),
    volume BIGINT,
    change_pct DECIMAL(8,4),  -- Pre-calculated: ((close - prev_close) / prev_close) * 100
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(ticker, date)
);

-- Indexes for fast queries
CREATE INDEX idx_prices_ticker_date ON prices(ticker, date DESC);
CREATE INDEX idx_prices_date ON prices(date DESC);
CREATE INDEX idx_prices_change_pct ON prices(change_pct DESC);

-- ============================================
-- NEWS_ARTICLES TABLE
-- Raw news articles with metadata
-- ============================================
CREATE TABLE news_articles (
    id SERIAL PRIMARY KEY,
    source VARCHAR(100),           -- e.g., "Reuters", "Bloomberg", "Finnhub"
    title TEXT NOT NULL,
    url TEXT,
    published_at TIMESTAMP,
    tickers TEXT[],                -- Array of mentioned tickers ['NVDA', 'AMD']
    content TEXT,                  -- Full article text
    summary TEXT,                  -- Optional: LLM-generated summary
    created_at TIMESTAMP DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_news_published ON news_articles(published_at DESC);
CREATE INDEX idx_news_tickers ON news_articles USING GIN(tickers);
CREATE INDEX idx_news_source ON news_articles(source);

-- ============================================
-- NEWS_CHUNKS TABLE
-- Chunked articles for RAG with embeddings
-- ============================================
CREATE TABLE news_chunks (
    id SERIAL PRIMARY KEY,
    article_id INTEGER REFERENCES news_articles(id) ON DELETE CASCADE,
    chunk_index INTEGER,           -- Order within article (0, 1, 2, ...)
    content TEXT NOT NULL,         -- Chunk text (~300-500 tokens)
    token_count INTEGER,           -- Actual token count
    embedding vector(384),         -- BGE-small-en-v1.5 dimension
    created_at TIMESTAMP DEFAULT NOW()
);

-- Vector similarity index (IVFFlat for approximate search)
-- Note: IVFFlat requires data to exist before index creation for optimal performance
-- For MVP with small data, we'll use exact search initially
CREATE INDEX idx_chunks_embedding ON news_chunks 
USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Index for article lookups
CREATE INDEX idx_chunks_article ON news_chunks(article_id);

-- ============================================
-- QUERY_LOG TABLE (For eval tracking)
-- ============================================
CREATE TABLE query_log (
    id SERIAL PRIMARY KEY,
    question TEXT NOT NULL,
    query_type VARCHAR(10),        -- 'rag' or 'sql'
    response TEXT,
    sql_generated TEXT,
    latency_ms INTEGER,
    success BOOLEAN,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_query_log_created ON query_log(created_at DESC);
