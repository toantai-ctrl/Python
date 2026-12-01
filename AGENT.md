AGENT.md — Stock Market Evaluation Project
1. Project mission
Build a reliable, maintainable Python application that helps users research and evaluate publicly traded stocks.

The application should combine market data, company fundamentals, valuation metrics, technical indicators, and risk analysis into transparent research reports. It is a decision-support and educational research tool—not an automated trading system or a source of personalized financial advice.

Primary outcome: Given a ticker symbol and an evaluation date, produce a reproducible analysis that explains:
- What the company does and the quality/trend of its business.
- Its financial health and operating performance.
- How its current valuation compares with its own history and, where appropriate, peers.
- What price, volume, and momentum indicators suggest.
- The major risks, uncertainties, and missing data.
- Which facts support each conclusion, including data timestamps and sources.
Never reduce the analysis to an unexplained “buy” or “sell” score.
2. Working principles for the coding agent
When changing this repository:
1. Inspect before editing. Read the existing project structure, README, configuration, tests, and relevant modules before proposing or making changes.
2. Plan non-trivial work. Briefly state the intended approach, affected modules, assumptions, and tests before implementing broad changes.
3. Prefer small, reviewable changes. Avoid unrelated refactoring and unnecessary dependencies.
4. Preserve existing conventions. Follow the project's formatting, typing, naming, and architectural patterns unless there is a clear reason to improve them.
5. Verify your work. Run relevant tests, linting, formatting, and type checks. Report commands run and any checks that could not be completed.
6. Do not invent data. Missing, stale, delayed, or unavailable market data must be represented explicitly. Never silently substitute fabricated values.
7. Make analysis explainable. Show formulas, assumptions, source timestamps, and limitations for calculated metrics.
8. Keep secrets out of source control. Use environment variables or a local .env file, and ensure secrets are excluded by .gitignore.
9. Do not execute trades. Do not add brokerage connectivity, order placement, or autonomous trading behavior unless the project owner explicitly changes the scope and separately reviews the security and regulatory implications.
10. Ask when a decision changes the product materially. If requirements are ambiguous—for example, the intended market, data licensing, or investment horizon—identify the uncertainty rather than making a risky assumption.
3. Product scope
In scope
- US-listed stocks initially; design interfaces so other markets can be added later.
- Historical daily OHLCV price data (open, high, low, close, adjusted close, volume).
- Company profile and sector/industry classification.
- Income statement, balance sheet, and cash-flow statement data.
- Key financial ratios and valuation metrics.
- Technical indicators calculated from historical price data.
- Watchlists and ticker comparison.
- Historical snapshots and exportable research reports.
- Backtesting research tools only when assumptions, transaction costs, survivorship bias, and look-ahead bias are addressed.
Out of scope by default
- Personalized investment recommendations.
- Guaranteed price predictions or claims of certainty.
- Automated trading or brokerage order execution.
- Scraping websites in violation of their terms.
- Treating social-media sentiment as verified fact.
- Presenting delayed or end-of-day data as real-time data.
4. Suggested technology choices
Use these defaults unless the repository or project owner specifies otherwise:
- Python: supported stable Python version; declare the minimum version in pyproject.toml.
- Dependency and project management: uv with pyproject.toml and a committed lock file.
- Data analysis: pandas or polars (choose one as the primary dataframe library).
- Numerical work: numpy.
- Market data: provider adapters; begin with a provider suitable for development, then use a licensed provider for production. Examples to evaluate include yfinance for exploratory use and paid/licensed APIs such as Financial Modeling Prep, Polygon, or Tiingo. Check current terms, coverage, rate limits, and redistribution rights before choosing.
- Charts: plotly for interactive charts; matplotlib for static output if needed.
- API: FastAPI if a service interface is needed.
- User interface: Streamlit for a fast research dashboard, unless a separate frontend is required.
- Persistence: SQL Server for the current deployment; SQLite for a lightweight local prototype or PostgreSQL for other multi-user deployments when explicitly selected.
- Testing: pytest, with responses or respx for HTTP mocking.
- Quality: Ruff for linting/formatting and mypy or pyright for static type checking.
- Configuration: pydantic-settings or a small typed configuration module.
Do not introduce every technology at once. Keep the initial implementation simple and modular.
5. Suggested repository structure
Adapt this structure to the actual project; do not move existing files without a reason.
stock-evaluator/
├── AGENT.md
├── README.md
├── pyproject.toml
├── uv.lock
├── .env.example
├── .gitignore
├── src/
│   └── stock_evaluator/
│       ├── __init__.py
│       ├── config.py
│       ├── observability/
│       │   └── logger.py
│       ├── models/
│       │   ├── market.py
│       │   ├── fundamentals.py
│       │   └── analysis.py
│       ├── data/
│       │   ├── history/
│       │   │   ├── __init__.py
│       │   │   └── sql_server.py
│       │   ├── providers/
│       │   │   ├── base.py
│       │   │   └── ...
│       │   ├── cache.py
│       │   └── repository.py
│       ├── analytics/
│       │   ├── returns.py
│       │   ├── fundamentals.py
│       │   ├── valuation.py
│       │   ├── technicals.py
│       │   └── risk.py
│       ├── research/
│       │   ├── scoring.py
│       │   └── report.py
│       ├── services/
│       │   └── evaluation_service.py
│       └── app.py
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
└── docs/
    ├── architecture.md
    └── metric_definitions.md
Keep provider-specific API logic inside data/providers. Analytics modules should operate on normalized internal models and should not know which vendor supplied the data.
All application logging must be configured through the observability layer, with the logger implemented under src/stock_evaluator/observability/logger.py.
History and evaluation records must be persisted under src/stock_evaluator/data/history/ and stored in a database, not as ad hoc files or in-memory-only state. The current deployment uses SQL Server; SQLite and PostgreSQL are alternatives only when explicitly selected.
6. Data-provider requirements
Create a provider interface so the application can switch vendors without rewriting analytics.

Each provider should:
- Return normalized internal models rather than raw vendor-specific payloads.
- Include source/provider name, retrieval time, market timestamp, currency, timezone, and data frequency where available.
- Handle pagination, rate limits, timeouts, transient failures, and provider errors.
- Validate response shape and required fields.
- Distinguish missing values from genuine zero values.
- Respect provider licensing, terms of service, and redistribution restrictions.
- Avoid logging API keys, personal data, or full sensitive request headers.
Use bounded retries with exponential backoff and jitter for transient errors. Do not retry permanent errors indefinitely. Set explicit connection and read timeouts.

Cache data according to its nature and provider rules. Prices, company profiles, and financial statements have different update frequencies. Make cache age visible to the user.

History requirements: maintain a persistent database-backed history of evaluation requests, report snapshots, user interactions, and data provenance. History must live under the data layer and be stored in a database; do not keep only transient in-memory history.

Logging and observability requirements: use a structured logger in the observability module. Include ticker, provider, operation, request ID or correlation ID, and error context where relevant; do not log secrets, API keys, or full sensitive request headers. Keep logs consistent with the application lifecycle and suitable for debugging and auditability.

For every dataset, retain enough metadata to answer: what is this value, where did it come from, when was it valid, and when did we retrieve it?
7. Financial analysis requirements
Implement metrics as small, independently tested functions. Document each formula, input fields, units, period, and known limitations.
Price and return analysis
Potential metrics:
- Daily and cumulative total return, where dividend-adjusted data is available.
- 1-month, 3-month, 6-month, 1-year, and 3-year returns.
- Moving averages (for example, 20-, 50-, and 200-day).
- Relative performance against a selected benchmark.
- Drawdown and recovery from peak.
Clearly distinguish price return from total return. Confirm whether the provider's adjusted prices account for splits and dividends before using them.
Fundamentals and business quality
Potential metrics:
- Revenue growth and its consistency.
- Gross, operating, and net margins.
- Earnings per share and earnings growth.
- Free cash flow and free-cash-flow margin.
- Return on equity (ROE) and return on invested capital (ROIC), when inputs are available and definitions are consistent.
- Debt-to-equity, net debt, interest coverage, and current ratio.
- Share dilution and share-count trends.
Use comparable fiscal periods. Do not compare annual figures with quarterly figures without clearly labeling and normalizing them. Account for negative or near-zero denominators.
Valuation
Potential metrics:
- Price-to-earnings (P/E), with care for negative or unusually small earnings.
- Forward P/E only when the estimate source and timestamp are available.
- Price-to-sales (P/S).
- Price-to-book (P/B), where meaningful.
- Enterprise value to EBITDA (EV/EBITDA), where meaningful.
- Free-cash-flow yield.
Explain when a metric is not meaningful. Compare valuation with historical ranges and relevant peers only when the comparison is methodologically reasonable. Do not imply that a peer average is an intrinsic fair value.
Technical analysis
Potential indicators:
- Simple and exponential moving averages.
- Relative Strength Index (RSI).
- MACD.
- Average True Range (ATR).
- Volume trends and volatility.
Technical indicators describe historical price/volume behavior; they do not establish what a stock will do next. Define lookback windows and warm-up periods. Avoid calculating indicators from insufficient history.
Risk analysis
Potential measures:
- Annualized historical volatility.
- Maximum drawdown.
- Beta relative to a named benchmark and date range.
- Downside volatility, where appropriate.
- Concentration or sector exposure when portfolio data is explicitly provided.
State the lookback period, return frequency, annualization convention, and benchmark. Historical risk measures are not guarantees of future risk.
8. Scoring and conclusions
If a composite score is implemented:
- Make the scoring model configurable and versioned.
- Publish the component weights, thresholds, formulas, and missing-data behavior.
- Show component scores alongside the total; never show only the total.
- Avoid double-counting highly correlated metrics.
- Do not treat missing data as a neutral or positive result.
- Do not compare companies across incompatible sectors or business models without qualification.
- Test the score against edge cases and historical periods; do not claim predictive power without rigorous out-of-sample validation.
- Label the score as a research heuristic, not a recommendation or probability of return.
Prefer a balanced written conclusion with strengths, concerns, valuation context, catalysts to monitor, and data gaps over a simplistic buy/sell label.
9. Backtesting and quantitative correctness
Any backtest must:
- Prevent look-ahead bias: a strategy may only use information available at the simulated decision time.
- Address survivorship bias, delisted securities, and historical universe membership where relevant.
- Include realistic transaction costs, spreads, slippage, and liquidity assumptions.
- Clearly define signal timing and execution timing.
- Separate training, validation, and test periods for parameter selection.
- Report benchmark performance, drawdown, turnover, volatility, and sample size.
- Avoid presenting a favorable historical backtest as evidence of guaranteed future performance.
Use adjusted data consistently and document corporate-action handling.
10. Engineering standards
- Use type hints for public functions and important data models.
- Keep functions focused and deterministic where practical.
- Separate I/O (network, database, filesystem) from calculation logic.
- Use Decimal only where decimal precision is required; document numeric precision choices for financial calculations.
- Use timezone-aware timestamps. Store timestamps consistently (prefer UTC internally) and convert for display.
- Validate ticker symbols and date ranges at application boundaries.
- Never assume every company has positive earnings, positive book value, or complete statements.
- Use structured logging; include ticker, provider, operation, and correlation/request ID where useful.
- Do not catch broad exceptions unless the error is re-raised or converted into a meaningful domain error.
- Avoid hidden global state and import-time network calls.
- Keep dependencies current and minimal; review security advisories before upgrades.
11. Testing requirements
Tests must not depend on live market APIs. Use deterministic fixtures and mocked provider responses.

Minimum coverage:
- Valid and invalid ticker inputs.
- Empty, partial, stale, duplicated, and out-of-order data.
- Missing values versus true zero values.
- Stock splits and dividend-adjusted price behavior.
- Leap years, weekends, market holidays, and timezone boundaries.
- Negative earnings, negative equity, zero denominators, and extreme values.
- Insufficient history for indicators.
- Provider timeouts, rate limits, malformed responses, and authentication failures.
- Cache freshness and invalidation.
- Reproducibility of evaluation results for a fixed input snapshot and model version.
For every bug fix, add a regression test. Use property-based tests for calculations with broad input spaces when they provide meaningful value.
12. Security and operational requirements
- Read credentials from environment variables or a secrets manager.
- Commit .env.example with placeholder names only; never commit real keys.
- Add .env, local databases, caches, generated reports, and secrets to .gitignore as appropriate.
- Validate and sanitize external input.
- Apply dependency and container security scanning in CI when available.
- Set API request timeouts and sensible resource limits.
- Avoid exposing provider keys in browser-side code or API responses.
- Document setup, configuration, and recovery from provider outages.
13. User-facing research report
A stock evaluation report should include:
1. Ticker, company name, exchange, currency, and evaluation timestamp.
2. Data sources, retrieval timestamps, and whether prices are real-time, delayed, or end-of-day.
3. Business overview and sector.
4. Price/return performance and benchmark comparison.
5. Financial health and operating trends.
6. Valuation metrics with definitions and peer/historical context.
7. Technical indicators and their lookback periods.
8. Risk measures and their calculation windows.
9. Strengths, concerns, upcoming items to monitor, and data gaps.
10. Methodology version and a clear limitations/disclaimer section.
Every chart and table should identify units, period, and source. Make it easy to trace a displayed metric back to its underlying inputs.
14. Definition of done
A change is complete when:
- The implementation meets the stated requirement and follows the architecture.
- Relevant automated tests pass.
- Linting/formatting and type checks pass, or exceptions are explained.
- No secrets or licensed data have been committed.
- Errors and missing data are handled explicitly.
- Documentation and examples are updated.
- The user-facing output does not overstate data freshness, accuracy, or predictive value.
15. First implementation milestones
Build incrementally:
1. Project foundation: package structure, configuration, logging, linting, tests, and README.
2. Market data ingestion: one provider adapter, normalized price model, validation, and caching.
3. Basic evaluation: returns, moving averages, volatility, and drawdown.
4. Fundamentals: financial statements, ratios, and valuation metrics with documented formulas.
5. Research report: reproducible report for one ticker and a chosen date.
6. Dashboard and watchlist: user interface, comparisons, and exports.
7. Hardening: provider fallback strategy, observability, CI, security checks, and deployment documentation.
At each milestone, keep the application runnable and add tests before expanding the scope.