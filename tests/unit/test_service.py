from datetime import UTC, datetime

from stock_evaluator.data.cache import DataCache
from stock_evaluator.data.providers.base import DemoProvider
from stock_evaluator.data.repository import MarketDataRepository
from stock_evaluator.models.analysis import EvaluationSummary
from stock_evaluator.services.evaluation_service import EvaluationService


class MemoryHistoryStore:
    def __init__(self) -> None:
        self.saved: list[dict[str, object]] = []

    def save(
        self,
        summary: EvaluationSummary,
        provider: str,
        market_data_timestamp: datetime,
        retrieved_at: datetime | None,
    ) -> int:
        self.saved.append(
            {
                "summary": summary,
                "provider": provider,
                "market_data_timestamp": market_data_timestamp,
                "retrieved_at": retrieved_at,
            }
        )
        return len(self.saved)


def test_evaluation_service_generates_summary(tmp_path) -> None:
    repository = MarketDataRepository(
        provider=DemoProvider(),
        cache=DataCache(tmp_path),
    )
    history_store = MemoryHistoryStore()
    service = EvaluationService(repository=repository, history_store=history_store)
    summary = service.evaluate_ticker("AAPL", "2024-01-31")
    assert summary.ticker == "AAPL"
    assert summary.company_name == "AAPL Demo Company"
    assert summary.price is not None
    assert summary.volatility is not None
    assert summary.annualized_return is not None
    assert summary.evaluation_date == datetime(2024, 1, 31, tzinfo=UTC)
    assert summary.notes
    assert history_store.saved[0]["summary"] is summary
    assert history_store.saved[0]["provider"] == "demo"
