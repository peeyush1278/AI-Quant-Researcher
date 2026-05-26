# AI Quant Research Lab

An elite, local-first, low-resource **AI-Powered Quantitative Research Platform** designed to operate as a miniature autonomous hedge-fund research lab. Optimized for consumer-grade systems (CPU-only, 32GB RAM, zero-budget), it provides end-to-end strategy generation, statistical feature engineering, machine learning forecasting, event-driven backtesting, and a real-time analytics terminal.

---

## Key System Features

- **Local LLM Swapping Runtime**: Dynamically loads and unloads quantized `.gguf` models (e.g., *Phi-3*, *DeepSeek-Coder*) to enforce strict RAM safety rules under 32GB on consumer CPUs.
- **2-Stage Machine Learning Forecasting**: Concurrently trains a fast `XGBoost` model for yield direction and a `PyTorch LSTM` network for price trend limits on raw historical parquets during quantitative sweeps.
- **Autonomous Strategy Compiler & Self-Correction**: Translates agent trading hypotheses into executable Python code, runs vectorized simulations, and automatically triggers an LLM-powered self-correction compiler if code errors out.
- **RAG-based Memory recall**: Employs local semantic vector searches using `sentence-transformers` (*BGE-Small-v1.5*) and Qdrant to load historical contextual cues.
- **Resilient Zero-Docker Mode**: Features built-in automatic fallbacks. If Docker databases are offline, it dynamically reroutes persistent operational data to a localized SQLite (`quant_local.db`) file.
- **Sharpe Ratio Allocations (Modern Portfolio Theory)**: Calculates Markowitz optimal weights by executing Sequential Least Squares Programming (SLSQP) on asset daily returns matrices.
- **Premium Analytics Terminal UI**: Implements a glassmorphic Next.js desktop interface displaying custom interactive SVG charts (backtest equity curve, portfolio allocations donut) and real-time CPU/RAM gauges.

---

## System Architecture

```mermaid
graph TD
    subgraph Client Layer
        UI[Next.js Premium Terminal] <--> |HTTP Polling & Actions| API[FastAPI Gateway]
    end

    subgraph Service Orchestration
        API <--> |SQLAlchemy Sessions| DB[(PostgreSQL / SQLite Resilient Fallback)]
        API --> |Queue Background Task| CEO[HedgeFundOrchestrator]
    end

    subgraph Core Quant Engine
        CEO --> |Step 2a: Regimes & Technicals| QA[QuantAgent]
        CEO --> |Step 2b: Neural Forecast| FE[ML Forecasting Engine]
        FE --> |Predict Returns| XGB[XGBoostRegressor]
        FE --> |Predict Price Limits| LSTM[PyTorch LSTM Network]
        API <--> |SLSQP Sharpe Weights| MPT[PortfolioOptimizer]
    end

    subgraph Memory & LLM Inference
        CEO <--> |Retrieve Context| Qdrant[(Qdrant Vector DB / Disabled Fallback)]
        CEO <--> |RAM Context Swapping| Router[Model Router Manager]
        Router <--> |Load / Unload GGUF on CPU| llama[llama-cpp-python Local Runtime]
    end
```

---

## Directory Structure

```
project/
├── frontend/             # Next.js & Tailwind UI analytics terminal
├── backend/              # FastAPI routers, database sessions, and system monitor scrapers
├── agents/               # 6 specialized LLM agents (Research, News, Quant, Strategy, Risk, Critic)
├── forecasting/          # XGBoost, Prophet, and PyTorch LSTM forecasting architectures
├── backtesting/          # Vectorized simulation engine and transaction costs models
├── portfolio/            # Sharpe allocation optimization models (Modern Portfolio Theory)
├── risk/                 # Volatility, VaR, Sharpe, and Sortino calculation suites
├── vector_db/            # Qdrant collection schemas and connection proxies
├── memory/               # Local BGE-small embedding generation and retrieval pipelines
├── pipelines/            # yfinance data ingestion and technical features calculators
├── orchestration/        # Dynamic LLM context router and execution SANDBOX managers
├── data/                 # Raw asset parquet caches (Git ignored)
├── models/               # Quantized .gguf models (Git ignored)
├── scripts/              # Command-line autonomous loops and evaluation pipelines
└── temp_strategies/      # Sandboxed strategies compiled on the fly (Git ignored)
```

---

## Multi-Agent Operations

The orchestrator operates six specialized agents to complete the research loop:

1. **Research Analyst**: Fetches yfinance news headlines and runs local sentiment grading combined with vector RAG context.
2. **News Intelligence Analyst**: Performs sentiment extraction on headlines to yield bullish/bearish scores.
3. **Quant Scientist**: Classifies active market regimes (trending, mean-reverting, volatile) and extracts indicators.
4. **Strategy Developer**: Synthesizes fundamental sentiment and regime technicals, proposes rules, and compiles them into executable Python classes.
5. **Chief Risk Officer (Risk Manager)**: skeletal evaluator checking for potential overfitting, tail risk, and execution bounds.
6. **Research Critic**: Harsh evaluator assessing backtest returns, transaction fees, and robustness scores.

---

## Quick Setup & Launch

### 1. Prerequisites
- **Python 3.10+** (ensure it's added to path)
- **Node.js 18+**
- **Docker Desktop** (optional - platform falls back to local SQLite if Docker is closed!)

### 2. Installation
Clone the repository and set up a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # Windows: .\venv\Scripts\activate

pip install -r backend/requirements.txt
```

### 3. Fetch Local Models
Place your GGUF models inside the `./models` directory:
- **phi-3-mini-4k-instruct-q4.gguf** (Microsoft Phi-3)
- **DeepSeek-Coder-V2-Lite-Instruct-Q4_K_M.gguf** (DeepSeek Coder)

*(You can use the helper script `python scripts/download_model.py` to fetch them automatically)*

### 4. Start Infrastructure (Optional)
If Docker is active, start your database containers:
```bash
docker-compose up -d
```
*(If skipped, the system automatically runs in zero-docker SQLite local mode).*

### 5. Launch Backend Server
```bash
cd backend
python main.py
```
*(Runs on `http://localhost:8000`. Confirms database fallbacks and model scanner assignments instantly).*

### 6. Launch Analytics Terminal
Open a new terminal window:
```bash
cd frontend
npm install
npm run dev
```
*(Open `http://localhost:3000` to access the premium analytics dashboard).*

---

## License

This project is licensed under the MIT License - see the LICENSE file for details.
