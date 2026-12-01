from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Protocol

import pyodbc

from stock_evaluator.config import Settings
from stock_evaluator.models.analysis import EvaluationSummary


class EvaluationHistoryStore(Protocol):
    def save(
        self,
        summary: EvaluationSummary,
        provider: str,
        market_data_timestamp: datetime,
        retrieved_at: datetime | None,
    ) -> int: ...


_CREATE_HISTORY_TABLE = """
IF OBJECT_ID(N'dbo.EvaluationHistory', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.EvaluationHistory (
        evaluation_id BIGINT IDENTITY(1,1) NOT NULL
            CONSTRAINT PK_EvaluationHistory PRIMARY KEY,
        ticker VARCHAR(16) NOT NULL,
        evaluation_date_utc DATETIME2(6) NOT NULL,
        market_data_timestamp_utc DATETIME2(6) NOT NULL,
        data_retrieved_at_utc DATETIME2(6) NULL,
        provider NVARCHAR(128) NOT NULL,
        summary_json NVARCHAR(MAX) NOT NULL
            CONSTRAINT CK_EvaluationHistory_SummaryJson CHECK (ISJSON(summary_json) = 1),
        created_at_utc DATETIME2(6) NOT NULL
            CONSTRAINT DF_EvaluationHistory_CreatedAt DEFAULT SYSUTCDATETIME()
    );
END;
IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name = N'IX_EvaluationHistory_Ticker_EvaluationDate'
      AND object_id = OBJECT_ID(N'dbo.EvaluationHistory')
)
BEGIN
    CREATE INDEX IX_EvaluationHistory_Ticker_EvaluationDate
        ON dbo.EvaluationHistory (ticker, evaluation_date_utc DESC);
END;
"""

_INSERT_HISTORY_ROW = """
INSERT INTO dbo.EvaluationHistory (
    ticker,
    evaluation_date_utc,
    market_data_timestamp_utc,
    data_retrieved_at_utc,
    provider,
    summary_json
)
OUTPUT INSERTED.evaluation_id
VALUES (?, ?, ?, ?, ?, ?);
"""


def _utc_naive(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC).replace(tzinfo=None)
    return value.astimezone(UTC).replace(tzinfo=None)


class SqlServerEvaluationHistoryStore:
    """Persists each evaluation summary to SQL Server."""

    def __init__(
        self,
        settings: Settings | None = None,
        connection_factory: Callable[..., pyodbc.Connection] | None = None,
    ) -> None:
        self.settings = settings or Settings()
        self._connection_factory = connection_factory or pyodbc.connect

    def save(
        self,
        summary: EvaluationSummary,
        provider: str,
        market_data_timestamp: datetime,
        retrieved_at: datetime | None,
    ) -> int:
        connection = None
        try:
            connection = self._connection_factory(
                self.settings.database_connection_string,
                timeout=self.settings.database_timeout,
            )
            cursor = connection.cursor()
            cursor.execute(_CREATE_HISTORY_TABLE)
            cursor.execute(
                _INSERT_HISTORY_ROW,
                summary.ticker,
                _utc_naive(summary.evaluation_date),
                _utc_naive(market_data_timestamp),
                _utc_naive(retrieved_at) if retrieved_at is not None else None,
                provider,
                json.dumps(asdict(summary), default=self._json_default, separators=(",", ":")),
            )
            row = cursor.fetchone()
            if row is None:
                raise RuntimeError("SQL Server did not return the inserted history identifier.")
            evaluation_id = int(row[0])
            connection.commit()
            return evaluation_id
        except Exception as exc:
            if connection is not None:
                connection.rollback()
            raise RuntimeError(
                "Failed to save evaluation history to the configured SQL Server."
            ) from exc
        finally:
            if connection is not None:
                connection.close()

    @staticmethod
    def _json_default(value: object) -> str:
        if isinstance(value, datetime):
            return value.isoformat()
        raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable.")
