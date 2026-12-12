"""Build local and cross-station inputs available at forecast issuance."""

import csv
import gzip
import json
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from io import TextIOWrapper
from math import cos, isfinite, sin, tau
from pathlib import Path
from statistics import median, quantiles
from tempfile import TemporaryDirectory
from typing import TextIO, TypedDict

from pm25.data import STATION_ARCHIVE_SHA256, observation_time, pm25_value
from pm25.targets import ForecastExample

METADATA_COLUMNS = ("station", "forecast_time", "target_time", "target_pm25")
CALENDAR_COLUMNS = ("hour_sin", "hour_cos", "month_sin", "month_cos")
NUMERIC_WEATHER_FIELDS = {"TEMP": "temp", "PRES": "pres", "DEWP": "dewp", "RAIN": "rain", "WSPM": "wspm"}
WEATHER_COLUMNS = (*NUMERIC_WEATHER_FIELDS.values(), "wind_direction")
NETWORK_COLUMNS = ("other_pm25_median", "other_pm25_iqr", "other_pm25_count")


@dataclass(frozen=True, slots=True)
class StationObservation:
    pm25: float | None
    weather: tuple[float | str | None, ...]


class FeatureSummary(TypedDict):
    archive_sha256: str
    test_start: str
    horizon_hours: int
    pm25_lags: list[int]
    rows: int
    observed_targets: int
    local_columns: list[str]
    network_columns: list[str]
    missing_by_column: dict[str, int]
    other_station_count_distribution: dict[str, int]


def read_weather(row: dict[str, str]) -> tuple[float | str | None, ...]:
    numeric = []
    for field in NUMERIC_WEATHER_FIELDS:
        raw = row[field]
        value = None if raw in ("NA", "") else float(raw)
        if value is not None and not isfinite(value):
            raise ValueError(f"Invalid weather measurement {raw!r} in {field}.")
        numeric.append(value)
    wind = row["wd"]
    return (*numeric, None if wind in ("NA", "") else wind)


def summarize_other_stations(observed: list[float]) -> tuple[float | None, float | None, int]:
    center = median(observed) if observed else None
    spread = None
    if len(observed) >= 2:
        lower, _, upper = quantiles(observed, n=4, method="inclusive")
        spread = upper - lower
    return center, spread, len(observed)


def collect_observations(
    rows: Iterable[dict[str, str]],
    *,
    start: datetime | None = None,
    end_exclusive: datetime | None = None,
) -> dict[str, dict[datetime, StationObservation]]:
    observations: dict[str, dict[datetime, StationObservation]] = defaultdict(dict)
    for row in rows:
        timestamp = observation_time(row)
        if (start is not None and timestamp < start) or (end_exclusive is not None and timestamp >= end_exclusive):
            continue
        station = row["station"]
        series = observations[station]
        if timestamp in series:
            raise ValueError(f"Duplicate observation for {station} at {timestamp}. Review the data checks.")
        series[timestamp] = StationObservation(pm25_value(row["PM2.5"]), read_weather(row))
    return observations


def write_feature_table(
    observations: dict[str, dict[datetime, StationObservation]],
    targets: Iterable[ForecastExample],
    output: TextIO,
    *,
    horizon_hours: int,
    test_start: date,
    pm25_lags: tuple[int, ...],
    test_period: bool = False,
) -> FeatureSummary:
    """Write one period using the same feature definitions for both input sets."""
    if not pm25_lags or pm25_lags[0] != 0 or tuple(sorted(set(pm25_lags))) != pm25_lags:
        raise ValueError("PM2.5 lags must be increasing, distinct and start at zero.")
    if horizon_hours < 1:
        raise ValueError("The forecast horizon must be positive.")
    horizon = timedelta(hours=horizon_hours)
    cutoff = datetime.combine(test_start, time.min)
    lag_offsets = [timedelta(hours=lag) for lag in pm25_lags]
    local_columns = [*CALENDAR_COLUMNS, *(f"pm25_lag_{lag}h" for lag in pm25_lags), *WEATHER_COLUMNS]
    feature_columns = [*local_columns, *NETWORK_COLUMNS]
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow([*METADATA_COLUMNS, *feature_columns])
    missing: Counter[str] = Counter()
    network_counts: Counter[int] = Counter()
    row_count = observed_targets = 0

    for example in targets:
        issued = example.forecast_time
        if (example.target_time >= cutoff) != test_period or example.target_time - issued != horizon:
            raise ValueError("A target timestamp is outside the requested period or horizon. Review the target alignment.")
        station = example.station
        series = observations.get(station, {})
        current = series.get(issued)
        if current is None:
            raise ValueError(f"No source row for {station} at {issued}. Rerun build-targets.")

        hour_angle = tau * issued.hour / 24
        month_angle = tau * (issued.month - 1) / 12
        calendar = (sin(hour_angle), cos(hour_angle), sin(month_angle), cos(month_angle))
        lag_values = [
            earlier.pm25 if (earlier := series.get(issued - offset)) is not None else None
            for offset in lag_offsets
        ]
        other_values = [
            other.pm25
            for other_station, other_series in observations.items()
            if other_station != station
            and (other := other_series.get(issued)) is not None
            and other.pm25 is not None
        ]
        center, spread, available_stations = summarize_other_stations(other_values)
        feature_values = (*calendar, *lag_values, *current.weather, center, spread, available_stations)
        missing.update(column for column, value in zip(feature_columns, feature_values, strict=True) if value is None)
        network_counts[available_stations] += 1
        row_count += 1
        observed_targets += example.target_pm25 is not None

        writer.writerow((
            station, issued.isoformat(timespec="minutes"), example.target_time.isoformat(timespec="minutes"),
            example.target_pm25, *feature_values,
        ))

    if not row_count:
        raise ValueError("There are no target examples in the requested period.")
    return {
        "archive_sha256": STATION_ARCHIVE_SHA256,
        "test_start": test_start.isoformat(),
        "horizon_hours": horizon_hours,
        "pm25_lags": list(pm25_lags),
        "rows": row_count,
        "observed_targets": observed_targets,
        "local_columns": local_columns,
        "network_columns": [*local_columns, *NETWORK_COLUMNS],
        "missing_by_column": {column: missing[column] for column in feature_columns},
        "other_station_count_distribution": {str(count): rows for count, rows in sorted(network_counts.items())},
    }


def write_features(
    path: Path,
    rows: Iterable[dict[str, str]],
    targets: Iterable[ForecastExample],
    *,
    horizon_hours: int,
    test_start: date,
    pm25_lags: tuple[int, ...],
    expected_rows: int,
    expected_observed_targets: int,
) -> FeatureSummary:
    """Publish the new feature artifacts only after reconciling the two row sets."""
    observations = collect_observations(rows, end_exclusive=datetime.combine(test_start, time.min))
    data_path = path.with_suffix(".csv.gz")
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temp_dir:
        stage = Path(temp_dir)
        staged_data = stage / data_path.name
        with (
            staged_data.open("wb") as file,
            gzip.GzipFile(filename="", fileobj=file, mode="wb", mtime=0) as compressed,
            TextIOWrapper(compressed, encoding="utf-8", newline="") as output,
        ):
            summary = write_feature_table(
                observations, targets, output, horizon_hours=horizon_hours, test_start=test_start, pm25_lags=pm25_lags,
            )
        if summary["rows"] != expected_rows or summary["observed_targets"] != expected_observed_targets:
            raise ValueError("The feature and target counts disagree. Rerun 'uv run --locked pm25 build-targets'.")
        staged_summary = stage / path.name
        staged_summary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        staged_data.replace(data_path)
        staged_summary.replace(path)
    return summary


def read_features(path: Path, *, horizon_hours: int, test_start: date, pm25_lags: tuple[int, ...]) -> FeatureSummary:
    try:
        summary = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path}. Run 'uv run --locked pm25 build-features' first.") from error
    if (
        not isinstance(summary, dict)
        or summary.get("archive_sha256") != STATION_ARCHIVE_SHA256
        or summary.get("test_start") != test_start.isoformat()
        or summary.get("horizon_hours") != horizon_hours
        or summary.get("pm25_lags") != list(pm25_lags)
    ):
        raise ValueError(f"{path} does not match the feature settings. Rerun 'uv run --locked pm25 build-features'.")
    return summary
