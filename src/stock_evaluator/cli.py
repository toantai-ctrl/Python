from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from datetime import date

from stock_evaluator.services.evaluation_service import EvaluationService


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="stock-evaluate",
        description="Evaluate a stock using today's date.",
    )
    parser.add_argument("ticker", help="Stock ticker symbol, for example UNH")
    args = parser.parse_args(argv)

    try:
        summary = EvaluationService().evaluate_ticker(
            args.ticker.upper(),
            evaluation_date=date.today().isoformat(),
        )
    except (ValueError, RuntimeError) as exc:
        print(f"Evaluation failed: {exc}", file=sys.stderr)
        return 1

    print(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
