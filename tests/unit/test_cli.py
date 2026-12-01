from datetime import UTC, date, datetime

from stock_evaluator import cli
from stock_evaluator.models.analysis import EvaluationSummary


def test_cli_evaluates_ticker_for_today(monkeypatch, capsys) -> None:
    calls: list[tuple[str, str | None]] = []
    today = date(2026, 11, 5)

    class FakeDate:
        @staticmethod
        def today() -> date:
            return today

    class FakeEvaluationService:
        def evaluate_ticker(
            self, ticker: str, evaluation_date: str | None = None
        ) -> EvaluationSummary:
            calls.append((ticker, evaluation_date))
            return EvaluationSummary(
                ticker=ticker,
                evaluation_date=datetime.combine(today, datetime.min.time(), tzinfo=UTC),
            )

    monkeypatch.setattr(cli, "date", FakeDate)
    monkeypatch.setattr(cli, "EvaluationService", FakeEvaluationService)

    result = cli.main(["unh"])

    assert result == 0
    assert calls == [("UNH", "2026-11-05")]
    assert "EvaluationSummary" in capsys.readouterr().out


def test_cli_reports_expected_evaluation_errors(monkeypatch, capsys) -> None:
    class FailingEvaluationService:
        def evaluate_ticker(self, _ticker: str, evaluation_date: str | None = None) -> None:
            raise RuntimeError("SQL Server is unavailable")

    monkeypatch.setattr(cli, "EvaluationService", FailingEvaluationService)

    result = cli.main(["UNH"])

    assert result == 1
    assert "SQL Server is unavailable" in capsys.readouterr().err
