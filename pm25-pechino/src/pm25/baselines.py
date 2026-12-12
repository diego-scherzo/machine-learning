"""Evaluate simple forecasts within the development period."""

import json
from bisect import bisect_right
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from math import sqrt
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TypedDict

from pm25.data import STATION_ARCHIVE_SHA256, observation_time, pm25_value
from pm25.targets import ForecastExample


class Scores(TypedDict):
    candidates: int
    observed_targets: int
    scored: int
    missing_at_origin: int
    coverage: float | None
    mae: float | None
    rmse: float | None


class ValidationBlock(Scores):
    start: str
    end_exclusive: str


class BaselineSummary(TypedDict):
    archive_sha256: str
    test_start: str
    horizon_hours: int
    validation_starts: list[str]
    development_examples: int
    blocks: list[ValidationBlock]
    overall: Scores


@dataclass(slots=True)
class ErrorTotals:
    candidates: int = 0
    observed_targets: int = 0
    scored: int = 0
    absolute: float = 0.0
    squared: float = 0.0

    def scores(self) -> Scores:
        return {
            "candidates": self.candidates,
            "observed_targets": self.observed_targets,
            "scored": self.scored,
            "missing_at_origin": self.observed_targets - self.scored,
            "coverage": self.scored / self.observed_targets if self.observed_targets else None,
            "mae": self.absolute / self.scored if self.scored else None,
            "rmse": sqrt(self.squared / self.scored) if self.scored else None,
        }


def evaluate_persistence(
    rows: Iterable[dict[str, str]],
    targets: Iterable[ForecastExample],
    *,
    horizon_hours: int,
    test_start: date,
    validation_starts: tuple[date, ...],
) -> BaselineSummary:
    """Score the measurement at issuance against the target at the configured horizon."""
    if not validation_starts or tuple(sorted(set(validation_starts))) != validation_starts:
        raise ValueError("Set evaluation.validation_starts to strictly increasing dates.")
    if validation_starts[-1] >= test_start:
        raise ValueError("Every validation block must start before the final test.")
    if horizon_hours < 1:
        raise ValueError("The forecast horizon must be positive.")

    horizon = timedelta(hours=horizon_hours)
    starts = [datetime.combine(start, time.min) for start in validation_starts]
    cutoff = datetime.combine(test_start, time.min)
    first_origin = starts[0] - horizon
    observations: dict[tuple[str, datetime], float | None] = {}
    for row in rows:
        timestamp = observation_time(row)
        if first_origin <= timestamp < cutoff:
            key = row["station"], timestamp
            if key in observations:
                raise ValueError(f"Duplicate observation for {key[0]} at {timestamp}. Review the data checks.")
            observations[key] = pm25_value(row["PM2.5"])

    totals = [ErrorTotals() for _ in starts]
    development_examples = 0
    for example in targets:
        development_examples += 1
        if example.target_time >= cutoff or example.target_time - example.forecast_time != horizon:
            raise ValueError("The target file contains an incorrect horizon or a final-test timestamp. Rerun build-targets.")
        block_index = bisect_right(starts, example.target_time) - 1
        if block_index < 0:
            continue
        block = totals[block_index]
        block.candidates += 1
        if example.target_pm25 is None:
            continue
        block.observed_targets += 1
        key = example.station, example.forecast_time
        if key not in observations:
            raise ValueError(f"No source row for {example.station} at {example.forecast_time}. Rerun build-targets.")
        prediction = observations[key]
        if prediction is None:
            continue
        error = prediction - example.target_pm25
        block.scored += 1
        block.absolute += abs(error)
        block.squared += error * error

    overall = ErrorTotals(
        candidates=sum(block.candidates for block in totals),
        observed_targets=sum(block.observed_targets for block in totals),
        scored=sum(block.scored for block in totals),
        absolute=sum(block.absolute for block in totals),
        squared=sum(block.squared for block in totals),
    )
    if not overall.scored:
        raise ValueError("No validation example has both the forecast-origin measurement and a measured target.")

    boundaries = (*validation_starts, test_start)
    return {
        "archive_sha256": STATION_ARCHIVE_SHA256,
        "test_start": test_start.isoformat(),
        "horizon_hours": horizon_hours,
        "validation_starts": [start.isoformat() for start in validation_starts],
        "development_examples": development_examples,
        "blocks": [
            {"start": start.isoformat(), "end_exclusive": end.isoformat(), **block.scores()}
            for start, end, block in zip(boundaries[:-1], boundaries[1:], totals, strict=True)
        ],
        "overall": overall.scores(),
    }


def write_baseline(path: Path, summary: BaselineSummary) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temp_dir:
        staged = Path(temp_dir) / path.name
        staged.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        staged.replace(path)


def read_baseline(
    path: Path, *, horizon_hours: int, test_start: date, validation_starts: tuple[date, ...]
) -> BaselineSummary:
    try:
        summary = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path}. Run 'uv run --locked pm25 evaluate-persistence' first.") from error
    if (
        not isinstance(summary, dict)
        or summary.get("archive_sha256") != STATION_ARCHIVE_SHA256
        or summary.get("test_start") != test_start.isoformat()
        or summary.get("horizon_hours") != horizon_hours
        or summary.get("validation_starts") != [start.isoformat() for start in validation_starts]
    ):
        raise ValueError(f"{path} does not match the evaluation settings. Rerun 'uv run --locked pm25 evaluate-persistence'.")
    return summary
