# Stock Evaluator

A research-focused Python toolkit for evaluating US-listed equities using normalized market data, fundamentals, technical indicators, and transparent methodology notes.

## Features

- Deterministic analytics utilities for returns, moving averages, volatility, valuation, and risk metrics.
- Yahoo Finance daily price history and annual fundamentals through a provider adapter.
- Normalized price and fundamentals models, with the demo provider retained for offline use and tests.
- Simple data caching and repository abstraction.
- Company-name and ticker lookup in the dashboard.
- Evaluation history persisted to SQL Server.
- Example evaluation service that combines metrics into a structured research summary.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e '.[dev]'
pytest
```

On Windows PowerShell, activate the virtual environment with:

```powershell
.\.venv\Scripts\Activate.ps1
```

By default, the application uses Yahoo Finance via `yfinance`. Set
`STOCK_EVALUATOR_PROVIDER=demo` in `.env` to use deterministic offline sample data.

Run an evaluation for today's date from PowerShell:

```powershell
uv run stock-evaluate UNH
```

Or, after installing the project, use `python -m stock_evaluator UNH`.

## Dashboard

Start the interactive UI from PowerShell:

```powershell
uv run streamlit run src/stock_evaluator/ui.py
```

Open the local URL printed by Streamlit, enter a ticker and evaluation date, then select
**Evaluate**. The dashboard displays the latest available daily price, returns and risk,
valuation ratios, price history, annual fundamentals, and source/methodology notes. Evaluation
results are saved to the configured SQL Server database.

Use the company search box in the dashboard's upper-right corner to find listed companies by
name or symbol. Select a matching equity result and choose **Use selected ticker** to populate
the evaluation form.

Evaluation summaries are persisted to the configured SQL Server database. The default local
configuration uses Windows Integrated authentication and `StockEvaluatorDB`; install Microsoft
ODBC Driver 18 for SQL Server and copy `.env.example` to `.env` if you need to override these
settings. SQL authentication can be enabled by setting
`STOCK_EVALUATOR_DATABASE_TRUSTED_CONNECTION=false` and supplying the database username and
password through environment variables. The application creates the history table and index if
they are missing; it does not create the database itself.

## Example

```python
from stock_evaluator.services.evaluation_service import EvaluationService

service = EvaluationService()
summary = service.evaluate_ticker("AAPL", "2026-11-01")
print(summary)
```

Yahoo Finance's daily prices represent the latest history available from the provider and are not guaranteed real-time quotes. Data availability, delays, and terms are controlled by the provider. This integration is intended for exploratory research; review applicable Yahoo Finance terms before relying on or redistributing data. The provider does not supply point-in-time historical fundamentals, so historical evaluations may include more recent annual statements.

## Changelog

### 2026-11-05
- Initial project scaffold created for the stock evaluator.
- Added Python packaging, dev tooling, and environment configuration.
- Added normalized market/fundamentals models and provider abstraction.
- Implemented return, valuation, technical, and risk analytics.
- Added evaluation service and unit tests to cover core behavior.
- Updated AGENT requirements for structured logging and database-backed history.
- Integrated Yahoo Finance daily prices and annual fundamentals as the default provider.
- Added SQL Server configuration and persistent evaluation-history storage.

## Notes

This project intentionally avoids automated trading logic or investment recommendations. It is designed to support explainable, reproducible research.
