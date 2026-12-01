from __future__ import annotations

import json
from datetime import UTC, datetime

from stock_evaluator.config import Settings
from stock_evaluator.data.history.sql_server import SqlServerEvaluationHistoryStore
from stock_evaluator.models.analysis import EvaluationSummary


class FakeCursor:
    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[object, ...]]] = []

    def execute(self, query: str, *parameters: object) -> FakeCursor:
        self.calls.append((query, parameters))
        return self

    def fetchone(self) -> tuple[int]:
        return (42,)


class FakeConnection:
    def __init__(self) -> None:
        self.fake_cursor = FakeCursor()
        self.committed = False
        self.rolled_back = False
        self.closed = False

    def cursor(self) -> FakeCursor:
        return self.fake_cursor

    def commit(self) -> None:
        self.committed = True

    def rollback(self) -> None:
        self.rolled_back = True

    def close(self) -> None:
        self.closed = True


def test_history_store_inserts_utc_timestamped_summary() -> None:
    connection = FakeConnection()
    connect_args: list[tuple[str, int]] = []

    def connect(connection_string: str, timeout: int) -> FakeConnection:
        connect_args.append((connection_string, timeout))
        return connection

    settings = Settings(
        database_server="localhost",
        database_name="StockEvaluatorDB",
        database_driver="ODBC Driver 18 for SQL Server",
    )
    store = SqlServerEvaluationHistoryStore(settings, connect)
    summary = EvaluationSummary(
        ticker="MSFT",
        evaluation_date=datetime(2026, 11, 5, 12, 0, tzinfo=UTC),
        company_name="Example",
        price=123.45,
    )

    inserted_id = store.save(
        summary=summary,
        provider="Yahoo Finance via yfinance",
        market_data_timestamp=datetime(2026, 11, 5, 9, 30, tzinfo=UTC),
        retrieved_at=datetime(2026, 11, 5, 12, 1, tzinfo=UTC),
    )

    assert inserted_id == 42
    assert connection.committed
    assert connection.closed
    assert len(connection.fake_cursor.calls) == 2
    insert_query, values = connection.fake_cursor.calls[1]
    assert "INSERT INTO dbo.EvaluationHistory" in insert_query
    assert values[0] == "MSFT"
    assert values[1] == datetime(2026, 11, 5, 12, 0)
    assert json.loads(str(values[5]))["ticker"] == "MSFT"
    assert "DATABASE=StockEvaluatorDB" in connect_args[0][0]
    assert "Trusted_Connection=yes" in connect_args[0][0]


def test_history_store_rolls_back_and_surfaces_database_errors() -> None:
    connection = FakeConnection()

    def connect(_connection_string: str, timeout: int) -> FakeConnection:
        assert timeout > 0
        return connection

    class BrokenCursor(FakeCursor):
        def execute(self, query: str, *parameters: object) -> FakeCursor:
            if query.lstrip().startswith("INSERT"):
                raise OSError("database unavailable")
            return super().execute(query, *parameters)

    connection.fake_cursor = BrokenCursor()
    store = SqlServerEvaluationHistoryStore(Settings(), connect)
    summary = EvaluationSummary(
        ticker="MSFT",
        evaluation_date=datetime(2026, 11, 5, tzinfo=UTC),
    )

    try:
        store.save(
            summary=summary,
            provider="test",
            market_data_timestamp=datetime(2026, 11, 5, tzinfo=UTC),
            retrieved_at=None,
        )
    except RuntimeError as error:
        assert "Failed to save evaluation history" in str(error)
    else:
        raise AssertionError("Database errors must be surfaced.")

    assert connection.rolled_back
    assert connection.closed
