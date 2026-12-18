"""Build the data quality report of the development rows and check them for inconsistencies."""

from collections import Counter, defaultdict
from datetime import datetime, timedelta
from itertools import combinations
from typing import TypedDict

import numpy as np


NUMERIC_FEATURES = ("PM2.5", "PM10", "SO2", "NO2", "CO", "O3", "TEMP", "PRES", "DEWP", "RAIN", "WSPM")
CATEGORICAL_FEATURES = ("wd", "station")
WEATHER_FEATURES = ("TEMP", "PRES", "DEWP", "RAIN", "WSPM")
# Columns whose largest value could be the upper limit of an instrument or of the recording system.
CEILING_FEATURES = ("PM2.5", "PM10", "SO2", "CO")
# A concentration repeated unchanged for this many hours is worth a look at the instrument.
FLAT_RUN_HOURS = 12
# Differences between PM2.5 and PM10 above this margin are reported separately from small ones.
PM_MARGIN = 10.
MISSING_MARKERS = ("NA", "")
ONE_HOUR = timedelta(hours=1)


class QualityReport(TypedDict):
    rows: int
    numeric: dict[str, dict]
    categorical: dict[str, dict]
    pm25_above_pm10: dict
    identical_weather: list[list[str]]
    flat_runs: dict
    ceilings: dict[str, dict]


class QualityCollector:
    """Accumulate the development rows one at a time and summarise them at the end."""

    def __init__(self) -> None:
        self.rows = 0
        self.numeric: dict[str, list[float]] = defaultdict(list)
        self.categorical: dict[str, Counter[str]] = defaultdict(Counter)
        self.weather: dict[str, dict[datetime, tuple[str, ...]]] = defaultdict(dict)
        self.pm25: dict[str, dict[datetime, float]] = defaultdict(dict)
        self.paired = self.above = self.far_above = 0

    def add(self, row: dict[str, str], timestamp: datetime) -> None:
        self.rows += 1
        values = {}
        for name in NUMERIC_FEATURES:
            text = row.get(name, "NA")
            if text not in MISSING_MARKERS:
                values[name] = float(text)
                self.numeric[name].append(values[name])
        for name in CATEGORICAL_FEATURES:
            text = row.get(name, "NA")
            if text not in MISSING_MARKERS:
                self.categorical[name][text] += 1
        station = row["station"]
        self.weather[station][timestamp] = tuple(row.get(name, "NA") for name in WEATHER_FEATURES)
        if "PM2.5" in values:
            self.pm25[station][timestamp] = values["PM2.5"]
            if "PM10" in values:
                self.paired += 1
                self.above += values["PM2.5"] > values["PM10"]
                self.far_above += values["PM2.5"] - values["PM10"] > PM_MARGIN

    def _numeric_summary(self, name: str) -> dict:
        values = np.asarray(self.numeric.get(name, []), dtype=float)
        summary = {"count": len(values), "missing_share": 1 - len(values) / self.rows,
                   "cardinality": len(np.unique(values))}
        if not len(values):
            return summary
        q1, median, q3 = np.quantile(values, [.25, .5, .75])
        return summary | {
            "min": float(values.min()), "q1": float(q1), "median": float(median), "mean": float(values.mean()),
            "q3": float(q3), "max": float(values.max()),
            "sd": float(values.std(ddof=1)) if len(values) > 1 else 0.,
        }

    def _categorical_summary(self, name: str) -> dict:
        counts = self.categorical.get(name, Counter())
        total = counts.total()
        top = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:2]
        return {
            "count": total, "missing_share": 1 - total / self.rows, "cardinality": len(counts),
            "modes": [{"value": value, "count": count, "share": count / total} for value, count in top],
        }

    def _flat_runs(self) -> dict:
        runs = hours = longest = 0
        for series in self.pm25.values():
            length, previous = 0, None
            for timestamp in [*sorted(series), None]:
                continues = (
                    timestamp is not None and previous is not None
                    and timestamp - previous == ONE_HOUR and series[timestamp] == series[previous]
                )
                if continues:
                    length += 1
                else:
                    if length >= FLAT_RUN_HOURS:
                        runs, hours, longest = runs + 1, hours + length, max(longest, length)
                    length = 1
                previous = timestamp
        return {"minimum_hours": FLAT_RUN_HOURS, "runs": runs, "hours": hours, "longest": longest}

    def report(self) -> QualityReport:
        ceilings = {}
        for name in CEILING_FEATURES:
            if values := self.numeric.get(name):
                top = max(values)
                ceilings[name] = {"max": top, "count": sum(value == top for value in values)}
        return {
            "rows": self.rows,
            "numeric": {name: self._numeric_summary(name) for name in NUMERIC_FEATURES},
            "categorical": {name: self._categorical_summary(name) for name in CATEGORICAL_FEATURES},
            "pm25_above_pm10": {
                "paired": self.paired, "above": self.above, "margin": PM_MARGIN, "above_by_margin": self.far_above,
            },
            "identical_weather": [
                [first, second] for first, second in combinations(sorted(self.weather), 2)
                if self.weather[first] == self.weather[second]
            ],
            "flat_runs": self._flat_runs(),
            "ceilings": ceilings,
        }


def format_numeric_report(report: QualityReport) -> list[str]:
    """One row for each continuous feature, as in the quality report printed by inspect-data."""
    widths = {"min": 7, "q1": 7, "median": 7, "mean": 7, "q3": 7, "max": 8, "sd": 7}
    labels = {"min": "Min", "q1": "Q1", "median": "Median", "mean": "Mean", "q3": "Q3", "max": "Max", "sd": "Std"}
    header = "".join(f"{labels[key]:>{width}}" for key, width in widths.items())
    lines = [
        f"Continuous features, development rows: {report['rows']}",
        f"{'Feature':<7}{'Count':>7}{'Miss%':>6}{'Card.':>6}{header}",
    ]
    for name, item in report["numeric"].items():
        cells = "".join(f"{item[key]:>{width}.1f}" for key, width in widths.items())
        lines.append(f"{name:<7}{item['count']:>7}{item['missing_share']:>6.1%}{item['cardinality']:>6}{cells}")
    return lines


def format_categorical_report(report: QualityReport) -> list[str]:
    """One row for each categorical feature, with its two most frequent values."""
    lines = [
        f"Categorical features, development rows: {report['rows']}",
        f"{'Feature':<8}{'Count':>7}{'Miss%':>6}{'Card.':>6}  Mode and second mode: rows (share)",
    ]
    for name, item in report["categorical"].items():
        modes = "  ".join(f"{mode['value']} {mode['count']} ({mode['share']:.1%})" for mode in item["modes"])
        lines.append(f"{name:<8}{item['count']:>7}{item['missing_share']:>6.1%}{item['cardinality']:>6}  {modes}")
    return lines


def format_consistency(report: QualityReport) -> list[str]:
    """Checks that compare columns, stations or consecutive hours."""
    pm, runs = report["pm25_above_pm10"], report["flat_runs"]
    pairs = ", ".join(f"{first} = {second}" for first, second in report["identical_weather"]) or "none"
    return [
        f"PM2.5 above PM10 in the same hour: {pm['above']} of {pm['paired']} hours "
        f"({pm['above'] / max(pm['paired'], 1):.2%})",
        f"  of which by more than {pm['margin']:g} ug/m3: {pm['above_by_margin']}",
        f"Stations with identical weather series: {pairs}",
        f"PM2.5 unchanged for {runs['minimum_hours']}+ hours: {runs['runs']} runs, {runs['hours']} hours, "
        f"longest {runs['longest']} h",
        "Column maximum (rows that reach it):",
        "  " + ", ".join(f"{name} {item['max']:g} ({item['count']})" for name, item in report["ceilings"].items()),
    ]
