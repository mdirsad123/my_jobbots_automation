<!-- FINTECH / ALGO-TRADING ONLY
This project is added to the candidate profile ONLY for the fintech_algotrading role
(quant developer, algo trader, trading systems, broker API, FinTech jobs).
pythondeveloper, dataengineer and aiengineer CVs never see it.
Facts come from the AlgoAgentX code base. Keep it truthful:
- no trading returns, win rate, AUM, client or user counts, production scale or regulatory claims
- independent project, never employment
-->

### **ALGOAGENTX – Independent Algorithmic-Trading & Backtesting Platform**
*Independent Project | Strategy Research, Backtesting & Broker-Connected Execution*

A Dockerized FinTech platform with a FastAPI backend and a Next.js/React frontend for writing trading strategies, backtesting them on historical candles, simulating prop-firm (funded account) challenge rules and running them on broker accounts through separate live workers.

- Built a backtesting engine that runs as Celery jobs, reports gross → trading costs → net results (spread, commission, slippage) with equity curves and trade analytics, and refuses to apply costs when the candle price basis (BID/MID/ASK) is unknown.
- Built a funded-account (prop-firm) simulator and rule engine: daily loss and drawdown limits, consistency rules, multi-phase challenges and versioned risk profiles, with the same rules guarding live funded accounts (daily capacity, exposure and protection checks).
- Integrated brokers behind one adapter interface: MetaTrader 5 (through a Windows agent), cTrader, TradeLocker, Upstox and a crypto exchange API, with authentication-failure guards, order protection and symbol mapping.
- Designed the live trading pipeline as separate workers for market data, strategy signals, execution, position management and broker reconciliation, with candle catch-up, session-gap handling, deployment locks and latency tracing.
- Researched and backtested systematic strategies on Gold (XAUUSD), GBPUSD and NAS100; strategies load dynamically and can be verified in a sandbox before deployment.

**Tech Stack:** Python | FastAPI | Next.js | React | PostgreSQL | Redis | Celery | Docker | Alembic | MetaTrader 5 | cTrader | TradeLocker | Upstox API | Backtesting | Risk Management | Market Data
