from __future__ import annotations

from datetime import UTC, date, datetime, time

from stock_evaluator.analytics.fundamentals import gross_margin, net_margin, revenue_growth
from stock_evaluator.analytics.returns import daily_return, moving_average
from stock_evaluator.analytics.risk import annualized_volatility, max_drawdown
from stock_evaluator.analytics.valuation import pb_ratio, pe_ratio, ps_ratio
from stock_evaluator.data.history.sql_server import (
    EvaluationHistoryStore,
    SqlServerEvaluationHistoryStore,
)
from stock_evaluator.data.repository import MarketDataRepository
from stock_evaluator.models.analysis import EvaluationSummary
from stock_evaluator.models.market import is_valid_ticker


class EvaluationService:
    """Aggregate a small stock evaluation summary for education and research."""

    def __init__(
        self,
        repository: MarketDataRepository | None = None,
        history_store: EvaluationHistoryStore | None = None,
    ) -> None:
        self.repository = repository or MarketDataRepository()
        self.history_store = (
            history_store if history_store is not None else SqlServerEvaluationHistoryStore()
        )

    def evaluate_ticker(
        self, ticker: str, evaluation_date: str | date | datetime | None = None
    ) -> EvaluationSummary:
        ticker = ticker.strip().upper()
        if not is_valid_ticker(ticker):
            raise ValueError("Ticker must contain 1-16 letters, numbers, dots, or hyphens.")

        requested_date: str | date | datetime | None = evaluation_date
        if isinstance(requested_date, str):
            try:
                requested_date = date.fromisoformat(requested_date)
            except ValueError as exc:
                raise ValueError("evaluation_date must use YYYY-MM-DD format.") from exc
        if isinstance(requested_date, datetime):
            as_of = requested_date.date()
            report_timestamp = (
                requested_date.replace(tzinfo=UTC)
                if requested_date.tzinfo is None
                else requested_date.astimezone(UTC)
            )
        elif isinstance(requested_date, date):
            as_of = requested_date
            report_timestamp = datetime.combine(as_of, time.min, tzinfo=UTC)
        else:
            as_of = None
            report_timestamp = datetime.now(UTC)

        profile = self.repository.get_company_profile(ticker)
        price_series = self.repository.get_price_history(ticker, end_date=as_of)
        if not price_series.bars:
            raise ValueError(f"No price data available for {ticker}.")

        close_values = [bar.close for bar in price_series.bars]
        adjusted_values = [
            bar.adjusted_close if bar.adjusted_close is not None else bar.close
            for bar in price_series.bars
        ]
        observed_returns = [value for value in daily_return(adjusted_values) if value is not None]
        volatility = annualized_volatility(observed_returns)
        drawdown = max_drawdown(adjusted_values)
        moving_averages = moving_average(close_values, 20)
        fundamentals = self.repository.get_fundamentals(ticker)
        latest_fundamental = fundamentals[-1] if fundamentals else None
        revenue_series = [item.revenue for item in fundamentals if item.revenue is not None]
        price = close_values[-1]
        eps = latest_fundamental.diluted_eps if latest_fundamental else None
        revenue_per_share = None
        if latest_fundamental is not None:
            revenue = latest_fundamental.revenue
            shares = latest_fundamental.shares_outstanding
            if revenue is not None and shares not in (None, 0):
                revenue_per_share = revenue / shares
        book_value_per_share = (
            None
            if latest_fundamental is None
            or latest_fundamental.total_equity in (None, 0)
            or latest_fundamental.shares_outstanding in (None, 0)
            else (latest_fundamental.total_equity / latest_fundamental.shares_outstanding)
        )
        annualized_return = None
        if len(adjusted_values) > 1 and adjusted_values[0] > 0 and adjusted_values[-1] > 0:
            annualized_return = (adjusted_values[-1] / adjusted_values[0]) ** (
                252 / (len(adjusted_values) - 1)
            ) - 1
        summary = EvaluationSummary(
            ticker=ticker,
            evaluation_date=report_timestamp,
            company_name=profile.company_name,
            price=price,
            annualized_return=annualized_return,
            volatility=volatility,
            pe_ratio=pe_ratio(price, eps),
            ps_ratio=ps_ratio(price, revenue_per_share),
            pb_ratio=pb_ratio(price, book_value_per_share),
        )

        summary.notes.extend(
            [
                f"Price as of {price_series.bars[-1].timestamp.isoformat()}.",
                f"20-day moving average: {moving_averages[-1] if moving_averages else 'N/A'}.",
                f"Annualized volatility: {volatility}.",
                f"Max drawdown: {drawdown}.",
                f"Price data source: {price_series.source}; "
                f"retrieved at {price_series.retrieved_at or 'not supplied by provider'}.",
                "Daily market data is the provider's latest available history and is not "
                "guaranteed to be real-time.",
                "Fundamentals are annual statements supplied by the provider; historical "
                "evaluations are not point-in-time fundamental snapshots.",
            ]
        )

        if latest_fundamental is not None:
            summary.notes.append(
                f"Revenue growth: {revenue_growth(revenue_series)}; "
                f"gross margin: "
                f"{gross_margin(latest_fundamental.gross_profit, latest_fundamental.revenue)}; "
                f"net margin: "
                f"{net_margin(latest_fundamental.net_income, latest_fundamental.revenue)}."
            )

        self.history_store.save(
            summary=summary,
            provider=price_series.source,
            market_data_timestamp=price_series.bars[-1].timestamp,
            retrieved_at=price_series.retrieved_at,
        )
        return summary
