"""Run quality checks on the station data and store the results."""

import json
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from datetime import date, datetime, time, timedelta
from heapq import nsmallest
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TypedDict

from pm25.quality_report import QualityCollector, QualityReport
from pm25.data import STATION_ARCHIVE_SHA256, observation_time

ONE_HOUR = timedelta(hours=1)


class MissingCounts(TypedDict):
    na: int
    blank: int
    total: int
    share: float


class StationHourCounts(TypedDict):
    expected: int
    observed: int
    missing: int
    duplicate_keys: int
    extra_rows: int
    outside_calendar: int
    duplicate_examples: dict[str, int]
    missing_examples: list[str]


class ObservationPeriod(TypedDict):
    row_count: int
    start: str
    end: str


class ObservationSplit(TypedDict):
    test_start: str
    development: ObservationPeriod
    test: ObservationPeriod


class MissingRate(TypedDict):
    row_count: int
    missing_count: int
    share: float


class DevelopmentMissingness(TypedDict):
    overall: MissingRate
    by_station: dict[str, MissingRate]
    by_month: dict[str, MissingRate]
    by_station_month: dict[str, dict[str, MissingRate]]


class MissingRun(TypedDict):
    station: str
    start: str
    end: str
    hours: int


class MissingRunCounts(TypedDict):
    runs: int
    hours: int


class StationMissingRuns(MissingRunCounts):
    longest: MissingRun | None


class DevelopmentMissingRuns(StationMissingRuns):
    by_duration: dict[str, MissingRunCounts]
    by_station: dict[str, StationMissingRuns]


class DataSummary(TypedDict):
    archive_sha256: str
    row_count: int
    column_count: int
    station_count: int
    start: str
    end: str
    first_row: dict[str, str]
    rows_by_station: dict[str, int]
    missing_by_column: dict[str, MissingCounts]
    calendar_start: str
    calendar_end: str
    hours_by_station: dict[str, StationHourCounts]
    observation_split: ObservationSplit
    development_pm25_missing: DevelopmentMissingness
    development_pm25_runs: DevelopmentMissingRuns
    development_quality: QualityReport


def check_station_hours(
    counts: Counter[datetime], expected_hours: set[datetime]
) -> StationHourCounts:
    """Compare one station's distinct hours with the documented calendar."""
    missing_hours = expected_hours.difference(counts)
    duplicates = {timestamp: count for timestamp, count in counts.items() if count > 1}
    observed = len(expected_hours) - len(missing_hours)
    return {
        "expected": len(expected_hours),
        "observed": observed,
        "missing": len(missing_hours),
        "duplicate_keys": len(duplicates),
        "extra_rows": sum(count - 1 for count in duplicates.values()),
        "outside_calendar": len(counts) - observed,
        "duplicate_examples": {
            timestamp.isoformat(timespec="minutes"): duplicates[timestamp]
            for timestamp in nsmallest(3, duplicates)
        },
        "missing_examples": [
            timestamp.isoformat(timespec="minutes") for timestamp in nsmallest(3, missing_hours)
        ],
    }


def missing_rate(row_count: int, missing_count: int) -> MissingRate:
    return {
        "row_count": row_count,
        "missing_count": missing_count,
        "share": missing_count / row_count,
    }


def summarize_development_missingness(
    rows_by_group: Counter[tuple[str, date]], missing_by_group: Counter[tuple[str, date]]
) -> DevelopmentMissingness:
    """Derive both marginal breakdowns from the same station-month counts."""
    station_rows: Counter[str] = Counter()
    station_missing: Counter[str] = Counter()
    month_rows: Counter[str] = Counter()
    month_missing: Counter[str] = Counter()
    by_station_month: dict[str, dict[str, MissingRate]] = {}

    for (station, month), row_count in sorted(rows_by_group.items()):
        month_label = month.isoformat()[:7]
        missing_count = missing_by_group[station, month]
        station_rows[station] += row_count
        station_missing[station] += missing_count
        month_rows[month_label] += row_count
        month_missing[month_label] += missing_count
        by_station_month.setdefault(station, {})[month_label] = missing_rate(row_count, missing_count)

    return {
        "overall": missing_rate(rows_by_group.total(), missing_by_group.total()),
        "by_station": {
            station: missing_rate(count, station_missing[station])
            for station, count in station_rows.items()
        },
        "by_month": {
            month: missing_rate(count, month_missing[month])
            for month, count in sorted(month_rows.items())
        },
        "by_station_month": by_station_month,
    }


def iter_missing_runs(timestamps: Iterable[datetime]) -> Iterator[tuple[datetime, datetime]]:
    """Yield the inclusive ends of each run of consecutive missing hours."""
    start = end = None
    for timestamp in sorted(timestamps):
        if end is None or timestamp - end != ONE_HOUR:
            if start is not None and end is not None:
                yield start, end
            start = timestamp
        end = timestamp
    if start is not None and end is not None:
        yield start, end


def summarize_development_runs(
    stations: Iterable[str],
    timestamps_by_station: dict[str, Counter[datetime]],
    missing_by_station: dict[str, Counter[datetime]],
) -> DevelopmentMissingRuns:
    """Count runs only at observed hours where all PM2.5 fields are missing."""
    by_duration: dict[str, MissingRunCounts] = {
        band: {"runs": 0, "hours": 0} for band in ("1", "2-5", "6-23", "24+")
    }
    by_station: dict[str, StationMissingRuns] = {}
    longest = None

    for station in stations:
        station_counts: StationMissingRuns = {"runs": 0, "hours": 0, "longest": None}
        missing_hours = (
            timestamp
            for timestamp, count in missing_by_station.get(station, {}).items()
            if count == timestamps_by_station[station][timestamp]
        )
        for start, end in iter_missing_runs(missing_hours):
            hours = (end - start) // ONE_HOUR + 1
            if hours == 1:
                band = "1"
            elif hours < 6:
                band = "2-5"
            elif hours < 24:
                band = "6-23"
            else:
                band = "24+"
            by_duration[band]["runs"] += 1
            by_duration[band]["hours"] += hours
            station_counts["runs"] += 1
            station_counts["hours"] += hours
            station_longest = station_counts["longest"]
            if station_longest is None or hours > station_longest["hours"]:
                station_counts["longest"] = {
                    "station": station,
                    "start": start.isoformat(timespec="minutes"),
                    "end": end.isoformat(timespec="minutes"),
                    "hours": hours,
                }
        by_station[station] = station_counts
        station_longest = station_counts["longest"]
        if station_longest is not None and (longest is None or station_longest["hours"] > longest["hours"]):
            longest = station_longest

    return {
        "runs": sum(counts["runs"] for counts in by_duration.values()),
        "hours": sum(counts["hours"] for counts in by_duration.values()),
        "longest": longest,
        "by_duration": by_duration,
        "by_station": by_station,
    }


def summarize_rows(
    rows: Iterable[dict[str, str]],
    *,
    archive_sha256: str,
    calendar_start: datetime,
    calendar_end: datetime,
    test_start: date,
) -> DataSummary:
    """Measure quality and chronological coverage in a single CSV pass."""
    if calendar_end < calendar_start or any(
        bound != bound.replace(minute=0, second=0, microsecond=0)
        for bound in (calendar_start, calendar_end)
    ):
        raise ValueError("The station calendar requires ordered whole-hour bounds.")
    expected_hours = {
        calendar_start + offset * ONE_HOUR
        for offset in range((calendar_end - calendar_start) // ONE_HOUR + 1)
    }

    first_row = None
    start = end = None
    cutoff = datetime.combine(test_start, time.min)
    development_rows = test_rows = 0
    last_development = first_test = None
    timestamps_by_station: dict[str, Counter[datetime]] = defaultdict(Counter)
    na_counts: Counter[str] = Counter()
    blank_counts: Counter[str] = Counter()
    development_rows_by_group: Counter[tuple[str, date]] = Counter()
    development_missing_by_group: Counter[tuple[str, date]] = Counter()
    development_missing_hours: dict[str, Counter[datetime]] = defaultdict(Counter)

    quality = QualityCollector()

    for row in rows:
        if first_row is None:
            first_row = row
        timestamp = observation_time(row)
        station = row["station"]
        timestamps_by_station[station][timestamp] += 1
        if start is None or timestamp < start:
            start = timestamp
        if end is None or timestamp > end:
            end = timestamp

        if timestamp < cutoff:
            development_rows += 1
            quality.add(row, timestamp)
            group = (station, date(timestamp.year, timestamp.month, 1))
            development_rows_by_group[group] += 1
            if row["PM2.5"] in ("NA", ""):
                development_missing_by_group[group] += 1
                development_missing_hours[station][timestamp] += 1
            if last_development is None or timestamp > last_development:
                last_development = timestamp
        else:
            test_rows += 1
            if first_test is None or timestamp < first_test:
                first_test = timestamp

        for column, value in row.items():
            if value == "NA":
                na_counts[column] += 1
            elif value == "":
                blank_counts[column] += 1

    if first_row is None or start is None or end is None:
        raise ValueError("The station CSV files contain no observations.")
    if last_development is None or first_test is None:
        raise ValueError(f"The cutoff {test_start} must leave observations in both periods.")

    rows_by_station = {
        station: counts.total() for station, counts in sorted(timestamps_by_station.items())
    }
    row_count = sum(rows_by_station.values())
    if not last_development < cutoff <= first_test or development_rows + test_rows != row_count:
        raise ValueError("The chronological split must assign all rows to disjoint periods.")

    missing_by_column: dict[str, MissingCounts] = {}
    for column in first_row:
        na_count = na_counts[column]
        blank_count = blank_counts[column]
        total = na_count + blank_count
        missing_by_column[column] = {
            "na": na_count,
            "blank": blank_count,
            "total": total,
            "share": total / row_count,
        }

    development_missing = summarize_development_missingness(
        development_rows_by_group, development_missing_by_group
    )
    return {
        "archive_sha256": archive_sha256,
        "row_count": row_count,
        "column_count": len(first_row),
        "station_count": len(rows_by_station),
        "start": start.isoformat(timespec="minutes"),
        "end": end.isoformat(timespec="minutes"),
        "first_row": first_row,
        "rows_by_station": rows_by_station,
        "missing_by_column": missing_by_column,
        "development_pm25_missing": development_missing,
        "development_pm25_runs": summarize_development_runs(
            development_missing["by_station"], timestamps_by_station, development_missing_hours
        ),
        "development_quality": quality.report(),
        "calendar_start": calendar_start.isoformat(timespec="minutes"),
        "calendar_end": calendar_end.isoformat(timespec="minutes"),
        "hours_by_station": {
            station: check_station_hours(timestamps_by_station[station], expected_hours)
            for station in rows_by_station
        },
        "observation_split": {
            "test_start": test_start.isoformat(),
            "development": {
                "row_count": development_rows,
                "start": start.isoformat(timespec="minutes"),
                "end": last_development.isoformat(timespec="minutes"),
            },
            "test": {
                "row_count": test_rows,
                "start": first_test.isoformat(timespec="minutes"),
                "end": end.isoformat(timespec="minutes"),
            },
        },
    }


def write_summary(path: Path, summary: DataSummary) -> None:
    """Publish a complete JSON summary after writing it to a temporary file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temp_dir:
        staged_path = Path(temp_dir) / path.name
        staged_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        staged_path.replace(path)


def read_summary(path: Path, *, test_start: date) -> DataSummary:
    """Read saved checks for the pinned archive and configured cutoff."""
    try:
        summary = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path}. Run 'uv run --locked pm25 inspect-data' first.") from error

    if not isinstance(summary, dict) or summary.get("archive_sha256") != STATION_ARCHIVE_SHA256:
        raise ValueError(
            f"{path} does not match the pinned station archive. "
            "Rerun 'uv run --locked pm25 inspect-data'."
        )
    if "hours_by_station" not in summary:
        raise ValueError(f"{path} lacks the station-hour checks. Rerun 'uv run --locked pm25 inspect-data'.")
    split = summary.get("observation_split")
    if not isinstance(split, dict) or split.get("test_start") != test_start.isoformat():
        raise ValueError(
            f"{path} lacks a split for the configured cutoff {test_start}. "
            "Rerun 'uv run --locked pm25 inspect-data'."
        )
    if "development_pm25_missing" not in summary:
        raise ValueError(f"{path} lacks the development missingness checks. Rerun 'uv run --locked pm25 inspect-data'.")
    if "development_pm25_runs" not in summary:
        raise ValueError(f"{path} lacks the missing-hour runs. Rerun 'uv run --locked pm25 inspect-data'.")
    if "development_quality" not in summary:
        raise ValueError(f"{path} lacks the quality report. Rerun 'uv run --locked pm25 inspect-data'.")
    return summary


def format_first_row(first_row: dict[str, str]) -> list[str]:
    """List the fields of the first source row, one per line, as printed by inspect-data."""
    width = max(len(column) for column in first_row)
    return [f"{column:<{width}}  {value}" for column, value in first_row.items()]


def format_station_hours(summary: DataSummary) -> list[str]:
    """Lay out the station-hour checks, as printed by inspect-data."""
    lines = [f"{'Station':<16} {'Rows':>7} {'Expected':>9} {'Observed':>9} {'Dupl.keys':>10} {'Missing':>8} {'Outside':>8}"]
    for station, counts in summary["hours_by_station"].items():
        lines.append(
            f"{station:<16} {summary['rows_by_station'][station]:>7} "
            f"{counts['expected']:>9} {counts['observed']:>9} "
            f"{counts['duplicate_keys']:>10} {counts['missing']:>8} {counts['outside_calendar']:>8}"
        )
    return lines


def format_overview(summary: DataSummary) -> list[str]:
    """State the size and the date range of the dataset, as printed by inspect-data."""
    start = datetime.fromisoformat(summary["start"])
    end = datetime.fromisoformat(summary["end"])
    return [
        f"{'Dimensions':<25} {summary['row_count']} rows x {summary['column_count']} columns",
        f"{'Date range':<25} {start:%Y-%m-%d %H:%M} - {end:%Y-%m-%d %H:%M}",
    ]


def format_missing_columns(summary: DataSummary) -> list[str]:
    """Count the missing values of every column, as printed by inspect-data."""
    lines = [f"{'Column':<16} {'NA':>7} {'Blank':>7} {'Total':>7} {'Share':>7}"]
    for column, counts in summary["missing_by_column"].items():
        lines.append(f"{column:<16} {counts['na']:>7} {counts['blank']:>7} {counts['total']:>7} {counts['share']:>7.2%}")
    return lines


def format_split(summary: DataSummary) -> list[str]:
    """Show the chronological split of the observations, as printed by inspect-data."""
    split = summary["observation_split"]
    lines = [
        f"Chronological split of observations (test starts at midnight on {split['test_start']})",
        f"{'Period':<16} {'Rows':>7}  {'First hour':<16}  Last hour",
    ]
    for label, period in (("Development", split["development"]), ("Final test", split["test"])):
        first_hour = datetime.fromisoformat(period["start"])
        last_hour = datetime.fromisoformat(period["end"])
        lines.append(
            f"{label:<16} {period['row_count']:>7}  {first_hour:%Y-%m-%d %H:%M}  {last_hour:%Y-%m-%d %H:%M}"
        )
    return lines


def format_development_missing(summary: DataSummary) -> list[str]:
    """Give the PM2.5 gaps of the development period and the station-month with the largest share."""
    overall = summary["development_pm25_missing"]["overall"]
    cells = [
        (station, month, rate)
        for station, months in summary["development_pm25_missing"]["by_station_month"].items()
        for month, rate in months.items()
    ]
    station, month, peak = max(cells, key=lambda cell: cell[2]["share"])
    return [
        f"PM2.5 missing in development: {overall['missing_count']} of {overall['row_count']} rows ({overall['share']:.2%})",
        f"Largest station-month share: {station}, {month}, {peak['missing_count']} of {peak['row_count']} rows ({peak['share']:.2%})",
    ]


def format_missing_runs(summary: DataSummary) -> list[str]:
    """Summarize runs of consecutive missing PM2.5 hours, by duration and the longest one."""
    runs = summary["development_pm25_runs"]
    lines = [
        f"PM2.5 missing-hour runs in development: {runs['runs']} runs, {runs['hours']} hours",
        f"{'Duration (h)':<16} {'Runs':>7} {'Hours':>8}",
    ]
    lines += [f"{duration:<16} {counts['runs']:>7} {counts['hours']:>8}" for duration, counts in runs["by_duration"].items()]
    long_hours = sum(runs["by_duration"][band]["hours"] for band in ("6-23", "24+"))
    share = long_hours / runs["hours"] if runs["hours"] else 0
    lines.append(f"Runs of at least 6 h: {long_hours} of {runs['hours']} missing hours ({share:.1%})")
    if longest := runs["longest"]:
        lines.append(
            f"Longest run: {longest['station']}, {longest['hours']} hours, "
            f"{longest['start']} through {longest['end']} (inclusive)"
        )
    return lines
