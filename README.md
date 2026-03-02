# SignalSmith ⚡

**Market Intelligence Copilot** — Ask questions about stocks and get grounded, data-backed answers with citations.

![SignalSmith](https://img.shields.io/badge/version-0.1.0-blue) ![License](https://img.shields.io/badge/license-MIT-green) ![Python](https://img.shields.io/badge/python-3.12-yellow) ![React](https://img.shields.io/badge/react-18-61dafb)

SignalSmith combines **RAG (Retrieval-Augmented Generation)** and **NL2SQL** to answer market questions using real data. Ask about price movements, top movers, or recent news — and get answers backed by actual data, not hallucinations.

## ✨ Features

- **Natural Language Queries** — Ask questions like "What were the top gainers yesterday?" or "Show me NVDA's price history"
- **Smart Query Routing** — Automatically detects whether to use SQL (for data queries) or RAG (for news-based questions)
- **SQL Generation with Guardrails** — Generates safe, SELECT-only queries with row limits
- **Citation Support** — News-based answers include clickable source citations
- **Daily Market Brief** — At-a-glance view of top gainers and losers
- **Real-time Data** — Pulls live price data from Yahoo Finance and news from Finnhub
- **Beautiful Dark UI** — Modern, responsive interface built with React and TailwindCSS

## 🖼️ Screenshots

```
┌─────────────────────────────────────────────────────────┐
│  ⚡ SignalSmith          Market Intelligence Copilot   │
├─────────────────────────────────────────────────────────┤
│  📈 Market Brief                                       │
│  ┌─────────────────┐  ┌─────────────────┐               │
│  │ Top Gainers     │  │ Top Losers      │               │
│  │ GOOGL  +1.00%   │  │ MSFT   -0.44%   │               │
│  │ TSLA   +0.89%   │  │                 │               │  
│  │ AAPL   +0.34%   │  │                 │               │
│  └─────────────────┘  └─────────────────┘               │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  You: What were the top gainers yesterday?              │
│                                                         │
│ ⚡The top gainers yesterday were GOOGL (+1.00%),        │
│     TSLA (+0.89%), AAPL (+0.34%), and NVDA (+0.04%).    │
│                                                         │
│     ┌─────────────────────────────────────────────┐     │
│     │ ticker │ close   │ change_pct │ volume      │    │
│     │ GOOGL  │ $331.86 │ +1.00%     │ 33.8M       │    │
│     │ TSLA   │ $448.96 │ +0.89%     │ 61.5M       │    │
│     │ AAPL   │ $260.25 │ +0.34%     │ 45.2M       │    │
│     └─────────────────────────────────────────────┘    │
│                                                         │
│  [Ask about stocks, prices, or market news...]    [Send]│
└─────────────────────────────────────────────────────────┘
```

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| **Frontend** | React 18, Vite, TailwindCSS 4 |
| **Backend** | FastAPI, Python 3.12 |
| **Database** | PostgreSQL 16 + pgvector |
| **LLM** | Groq (Llama 3.3 70B) |
| **Embeddings** | BGE-small-en-v1.5 (local) |
| **Data Sources** | Yahoo Finance, Finnhub |

## 🚀 Quick Start

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- [Python 3.12+](https://www.python.org/downloads/)
- [Node.js 20+](https://nodejs.org/)
- [Groq API Key](https://console.groq.com/) (free)

### 1. Clone the repo

```bash
git clone https://github.com/vighz/signalsmith.git
cd signalsmith
```

### 2. Set up environment variables

```bash
cp .env.example .env
```

Edit `.env` and add your API keys:

```env
GROQ_API_KEY=gsk_your_key_here
FINNHUB_API_KEY=your_finnhub_key_here
DATABASE_URL=postgresql://signalsmith:signalsmith@localhost:5433/signalsmith
```

### 3. Start the database

```bash
docker-compose up -d
```

### 4. Set up the backend

```bash
cd backend
python -m venv venv
.\venv\Scripts\activate  # Windows
# source venv/bin/activate  # Mac/Linux

pip install -r requirements.txt
```

### 5. Run data ingestion (first time only)

```bash
python -m app.services.data_pipeline.runner --mode prices --period 1mo
```

### 6. Start the backend

```bash
uvicorn app.main:app --reload --port 8001
```

### 7. Start the frontend (new terminal)

```bash
cd frontend
npm install
npm run dev
```

### 8. Open the app

Navigate to **http://localhost:5173** 🎉

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/query` | Main Q&A endpoint |
| `GET` | `/api/daily-brief` | Top movers & headlines |

### Query Examples

```bash
# SQL query (price data)
curl -X POST http://localhost:8001/api/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What were the top gainers yesterday?"}'

# RAG query (news-based)
curl -X POST http://localhost:8001/api/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Why did NVDA stock move today?"}'
```

### Response Format

```json
{
  "success": true,
  "answer": "The top gainers yesterday were GOOGL (+1.00%), TSLA (+0.89%)...",
  "citations": [],
  "sql_query": "SELECT ticker, close, change_pct FROM prices...",
  "data": [
    {"ticker": "GOOGL", "close": "331.86", "change_pct": "1.00"}
  ],
  "latency_ms": 1072
}
```

## 🐳 Production Deployment

### Using Docker Compose

```bash
# Set environment variables
export GROQ_API_KEY=your_key
export FINNHUB_API_KEY=your_key

# Build and run
docker-compose -f docker-compose.prod.yml up -d --build
```

### Deploy to Render

1. **Create PostgreSQL** — Free tier, copy Internal Database URL
2. **Create Web Service** (backend):
   - Root Directory: `backend`
   - Build: `pip install -r requirements.txt`
   - Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Add env vars: `DATABASE_URL`, `GROQ_API_KEY`, `FINNHUB_API_KEY`
3. **Create Static Site** (frontend):
   - Root Directory: `frontend`
   - Build: `npm install && npm run build`
   - Publish: `dist`
   - Add env var: `VITE_API_URL=https://your-backend.onrender.com`

## 📁 Project Structure

```
signalsmith/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes.py        # API endpoints
│   │   │   └── models.py        # Pydantic models
│   │   ├── db/
│   │   │   ├── connection.py    # Database pool
│   │   │   └── init.sql         # Schema
│   │   ├── services/
│   │   │   ├── rag/             # RAG retrieval & generation
│   │   │   ├── nl2sql/          # SQL generation & guardrails
│   │   │   └── data_pipeline/   # Price & news ingestion
│   │   └── main.py              # FastAPI app
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/          # React components
│   │   ├── lib/                 # API client & utilities
│   │   ├── App.jsx
│   │   └── index.css            # TailwindCSS
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml           # Development
├── docker-compose.prod.yml      # Production
└── README.md
```

## 🔒 Security

SignalSmith implements several security measures for NL2SQL:

- ✅ **SELECT-only** — Only read queries allowed, no mutations
- ✅ **Table allowlist** — Only `prices` and `news_articles` accessible
- ✅ **Row limits** — Maximum 100 rows per query
- ✅ **Pattern blocking** — Detects and blocks SQL injection patterns
- ✅ **No user SQL** — Users cannot execute raw SQL

## 🎯 Roadmap

- [x] Core RAG pipeline
- [x] NL2SQL with guardrails
- [x] React frontend
- [x] Docker deployment
- [ ] User authentication
- [ ] Saved queries & watchlists
- [ ] Real-time price streaming
- [ ] Mobile app

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'feat: add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Groq](https://groq.com/) for lightning-fast LLM inference
- [pgvector](https://github.com/pgvector/pgvector) for vector similarity search
- [yfinance](https://github.com/ranaroussi/yfinance) for stock data
- [Finnhub](https://finnhub.io/) for financial news

---

**Built with ❤️ for retail investors who want data-driven insights.**
