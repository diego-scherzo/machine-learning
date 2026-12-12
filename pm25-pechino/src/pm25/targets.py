"""Align forecast hours with measured PM2.5 at the requested horizon."""

import csv
import gzip
import json
from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from io import TextIOWrapper
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TextIO, TypedDict

from pm25.data import STATION_ARCHIVE_SHA256, STATION_CALENDAR_END, observation_time, pm25_value


class DevelopmentTargetCounts(TypedDict):
    candidates: int
    available: int
    missing_value: int
    missing_row: int


class BoundaryExample(TypedDict):
    station: str
    forecast_time: str
    target_time: str


class TargetSummary(TypedDict):
    archive_sha256: str
    test_start: str
    horizon_hours: int
    input_rows: int
    development: DevelopmentTargetCounts
    test_candidates: int
    test_missing_rows: int
    origins_crossing_cutoff: int
    outside_calendar: int
    boundary_example: BoundaryExample | None


@dataclass(frozen=True, slots=True)
class ForecastExample:
    station: str
    forecast_time: datetime
    target_time: datetime
    target_pm25: float | None


def iter_development_targets(path: Path) -> Iterator[ForecastExample]:
    """Read the recorded origin and label of each development example."""
    try:
        source = gzip.open(path.with_suffix(".csv.gz"), "rt", encoding="utf-8", newline="")
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path.with_suffix('.csv.gz')}. Rerun 'uv run --locked pm25 build-targets'.") from error
    with source:
        for row in csv.DictReader(source):
            yield ForecastExample(
                station=row["station"],
                forecast_time=datetime.fromisoformat(row["forecast_time"]),
                target_time=datetime.fromisoformat(row["target_time"]),
                target_pm25=pm25_value(row["target_pm25"]),
            )


def build_targets(
    rows: Iterable[dict[str, str]],
    output: TextIO,
    *,
    horizon_hours: int,
    test_start: date,
    calendar_end: datetime = STATION_CALENDAR_END,
) -> TargetSummary:
    """Write development labels and count test keys without reading their PM2.5 values."""
    horizon = timedelta(hours=horizon_hours)
    if horizon <= timedelta(0):
        raise ValueError("The forecast horizon must be positive.")
    cutoff = datetime.combine(test_start, time.min)
    stations: dict[str, dict[datetime, str | None]] = defaultdict(dict)

    for row in rows:
        station = row["station"]
        timestamp = observation_time(row)
        if timestamp > calendar_end:
            raise ValueError(f"{station} has an observation beyond the documented calendar: {timestamp}.")
        series = stations[station]
        if timestamp in series:
            raise ValueError(f"Duplicate observation for {station} at {timestamp}. Review the data checks.")
        series[timestamp] = row["PM2.5"] if timestamp < cutoff else None

    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(("station", "forecast_time", "target_time", "target_pm25", "target_status"))
    development: DevelopmentTargetCounts = {"candidates": 0, "available": 0, "missing_value": 0, "missing_row": 0}
    test_candidates = test_missing_rows = origins_crossing_cutoff = outside_calendar = 0
    boundary_example = None

    for station, series in sorted(stations.items()):
        for forecast_time in sorted(series):
            target_time = forecast_time + horizon
            if target_time > calendar_end:
                outside_calendar += 1
                continue
            if target_time >= cutoff:
                test_candidates += 1
                test_missing_rows += target_time not in series
                if forecast_time < cutoff:
                    origins_crossing_cutoff += 1
                    if boundary_example is None:
                        boundary_example = {
                            "station": station,
                            "forecast_time": forecast_time.isoformat(timespec="minutes"),
                            "target_time": target_time.isoformat(timespec="minutes"),
                        }
                continue

            development["candidates"] += 1
            value = None
            if target_time not in series:
                development["missing_row"] += 1
                status = "missing_row"
            else:
                raw_value = series[target_time]
                if raw_value is not None:
                    value = pm25_value(raw_value)
                if value is None:
                    development["missing_value"] += 1
                    status = "missing_value"
                else:
                    development["available"] += 1
                    status = "available"
            writer.writerow((
                station,
                forecast_time.isoformat(timespec="minutes"),
                target_time.isoformat(timespec="minutes"),
                value,
                status,
            ))

    input_rows = sum(len(series) for series in stations.values())
    if not development["available"]:
        raise ValueError("No development examples have a measured target at the configured horizon.")

    return {
        "archive_sha256": STATION_ARCHIVE_SHA256,
        "test_start": test_start.isoformat(),
        "horizon_hours": horizon_hours,
        "input_rows": input_rows,
        "development": development,
        "test_candidates": test_candidates,
        "test_missing_rows": test_missing_rows,
        "origins_crossing_cutoff": origins_crossing_cutoff,
        "outside_calendar": outside_calendar,
        "boundary_example": boundary_example,
    }


def write_targets(
    summary_path: Path, rows: Iterable[dict[str, str]], *, horizon_hours: int, test_start: date
) -> TargetSummary:
    """Stage both outputs before replacing the previous run's files."""
    data_path = summary_path.with_suffix(".csv.gz")
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=summary_path.parent) as temp_dir:
        stage = Path(temp_dir)
        with (
            (stage / data_path.name).open("wb") as file,
            gzip.GzipFile(filename="", fileobj=file, mode="wb", mtime=0) as compressed,
            TextIOWrapper(compressed, encoding="utf-8", newline="") as output,
        ):
            summary = build_targets(rows, output, horizon_hours=horizon_hours, test_start=test_start)
        staged_summary = stage / summary_path.name
        staged_summary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        (stage / data_path.name).replace(data_path)
        staged_summary.replace(summary_path)
    return summary


def read_targets(path: Path, *, horizon_hours: int, test_start: date) -> TargetSummary:
    """Read counts for the configured target and pinned archive."""
    try:
        summary = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path}. Run 'uv run --locked pm25 build-targets' first.") from error
    if (
        not isinstance(summary, dict)
        or summary.get("archive_sha256") != STATION_ARCHIVE_SHA256
        or summary.get("test_start") != test_start.isoformat()
        or summary.get("horizon_hours") != horizon_hours
    ):
        raise ValueError(f"{path} does not match the dataset or forecast settings. Rerun 'uv run --locked pm25 build-targets'.")
    return summary
