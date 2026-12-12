"""Explore measured PM2.5 before the final test period."""

import json
from collections import defaultdict
from collections.abc import Iterable
from datetime import date, datetime, time
from itertools import combinations
from pathlib import Path
from statistics import StatisticsError, correlation, median, quantiles
from tempfile import TemporaryDirectory
from typing import TypedDict

from pm25.data import STATION_ARCHIVE_SHA256, observation_time, pm25_value


class Distribution(TypedDict):
    observed: int
    median: float | None
    p90: float | None


class StationPair(TypedDict):
    station_a: str
    station_b: str
    paired_hours: int
    pearson_r: float | None


class ExplorationSummary(TypedDict):
    archive_sha256: str
    test_start: str
    development_rows: int
    overall: Distribution
    monthly: dict[str, Distribution]
    station_pairs: list[StationPair]


def describe(values: list[float]) -> Distribution:
    if not values:
        return {"observed": 0, "median": None, "p90": None}
    return {
        "observed": len(values),
        "median": median(values),
        "p90": quantiles(values, n=10, method="inclusive")[8],
    }


def explore_pm25(rows: Iterable[dict[str, str]], *, test_start: date) -> ExplorationSummary:
    """Compare measured concentrations using coincident hours for each station pair."""
    cutoff = datetime.combine(test_start, time.min)
    all_values: list[float] = []
    values_by_month: dict[date, list[float]] = defaultdict(list)
    values_by_station: dict[str, dict[datetime, float | None]] = defaultdict(dict)
    development_rows = 0

    for row in rows:
        timestamp = observation_time(row)
        if timestamp >= cutoff:
            continue
        development_rows += 1
        station = row["station"]
        series = values_by_station[station]
        if timestamp in series:
            raise ValueError(f"Duplicate observation for {station} at {timestamp}. Review the data checks.")
        month_values = values_by_month[timestamp.date().replace(day=1)]
        value = pm25_value(row["PM2.5"])
        series[timestamp] = value
        if value is None:
            continue
        month_values.append(value)
        all_values.append(value)

    if not all_values:
        raise ValueError("The development period contains no measured PM2.5 values.")

    station_pairs: list[StationPair] = []
    for station_a, station_b in combinations(sorted(values_by_station), 2):
        series_a, series_b = values_by_station[station_a], values_by_station[station_b]
        left, right = [], []
        for timestamp in sorted(series_a.keys() & series_b.keys()):
            a, b = series_a[timestamp], series_b[timestamp]
            if a is not None and b is not None:
                left.append(a)
                right.append(b)
        try:
            coefficient = correlation(left, right)
        except StatisticsError:
            coefficient = None
        station_pairs.append({
            "station_a": station_a,
            "station_b": station_b,
            "paired_hours": len(left),
            "pearson_r": coefficient,
        })

    return {
        "archive_sha256": STATION_ARCHIVE_SHA256,
        "test_start": test_start.isoformat(),
        "development_rows": development_rows,
        "overall": describe(all_values),
        "monthly": {month.isoformat()[:7]: describe(values) for month, values in sorted(values_by_month.items())},
        "station_pairs": station_pairs,
    }


def write_exploration(path: Path, summary: ExplorationSummary) -> None:
    """Publish the complete exploration output after calculation succeeds."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temp_dir:
        staged_path = Path(temp_dir) / path.name
        staged_path.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        staged_path.replace(path)


def read_exploration(path: Path, *, test_start: date) -> ExplorationSummary:
    try:
        summary = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path}. Run 'uv run --locked pm25 explore-data' first.") from error
    if (
        not isinstance(summary, dict)
        or summary.get("archive_sha256") != STATION_ARCHIVE_SHA256
        or summary.get("test_start") != test_start.isoformat()
    ):
        raise ValueError(f"{path} does not match the dataset or cutoff. Rerun 'uv run --locked pm25 explore-data'.")
    return summary
