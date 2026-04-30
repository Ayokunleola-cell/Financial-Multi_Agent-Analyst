# Financial Multi-Agent Analyst

A sophisticated enterprise-grade web application for financial research and data analysis using a multi-agent AI system.

## 🏗️ Architecture

This application consists of two main components:

### Backend (Python + FastAPI)
A multi-agent system with specialized agents for:
- **Supervisor Agent** - Central orchestrator for task delegation
- **Market Data Agent** - Real-time & historical financial data (Yahoo Finance)
- **Financial Analysis Agent** - Technical indicators, fundamentals, risk metrics
- **News & Sentiment Agent** - News aggregation and sentiment analysis
- **Report Generation Agent** - Comprehensive financial reports

### Frontend (Next.js + React + TypeScript)
A modern, responsive dashboard featuring:
- Real-time stock quotes and analysis
- Interactive charts and visualizations
- Watchlist management
- Query history
- Report generation

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- (Optional) Redis for caching

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file and configure
copy .env.example .env
# Edit .env with your API keys

# Run the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run the development server
npm run dev
```

### Access the Application
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## 📋 Features

### Dashboard
- Market overview with popular stocks
- Quick analysis search
- Recent queries and activity
- Stats and insights

### Stock Analysis
- Real-time stock quotes
- Technical indicators (RSI, MACD, Bollinger Bands, SMAs)
- Fundamental analysis with valuation metrics
- News sentiment analysis
- AI-powered buy/sell/hold recommendations
- Risk assessment (Sharpe ratio, VaR, max drawdown)

### Watchlists
- Create and manage multiple watchlists
- Real-time quote updates
- Quick access to analysis

### Reports
- Comprehensive PDF/HTML reports
- Comparison reports
- Risk analysis reports

## 🔧 Configuration

### Backend Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key for LLM | Required |
| `DATABASE_URL` | Database connection string | SQLite |
| `SECRET_KEY` | JWT secret key | Change in production |
| `NEWS_API_KEY` | News API key | Optional |

### Frontend Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `NEXT_PUBLIC_API_URL` | Backend API URL | http://localhost:8000/api/v1 |

## 🔒 Security

- JWT-based authentication
- Password hashing with bcrypt
- CORS protection
- Rate limiting
- Input validation

## 📚 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Login and get token |
| POST | `/api/v1/query` | Execute financial query |
| GET | `/api/v1/market-data/{ticker}` | Get market data |
| GET | `/api/v1/news/{ticker}` | Get news & sentiment |
| GET | `/api/v1/watchlist` | Get user watchlists |

## 🛠️ Tech Stack

### Backend
- FastAPI
- LangGraph (Agent orchestration)
- SQLAlchemy (Async)
- yfinance
- VADER Sentiment

### Frontend
- Next.js 15
- React 19
- TypeScript
- Tailwind CSS

## 📝 License

MIT License

## ⚠️ Disclaimer

This application is for informational purposes only and does not constitute financial advice. Always consult with a qualified financial advisor before making investment decisions.
