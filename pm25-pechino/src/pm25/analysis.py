"""Summarize development data and the errors of the frozen holdout models."""

import gzip
import hashlib
import json
from collections.abc import Iterable
from datetime import datetime, time
from io import TextIOWrapper
from math import isclose
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

from pm25.config import ProjectConfig
from pm25.components import COMPONENT_COLUMNS, STATION_PREFIX, fit_components
from pm25.data import STATION_ARCHIVE_SHA256, observation_time, pm25_value
from pm25.data_checks import DataSummary
from pm25.exploration import ExplorationSummary
from pm25.features import WEATHER_COLUMNS, read_weather
from pm25.holdout import HoldoutEvaluation, HoldoutSummary, holdout_digest, select_holdout_training
from pm25.validation import score_errors, write_evaluation


MODEL_COLUMNS = (
    "ridge_local", "ridge_network", "forest_local", "forest_network", "boosting_local", "boosting_network",
    "knn_local", "knn_network",
)
OBSERVED_COLUMN = "target_pm25"
BANDS = ("below_p90", "p90_to_p99", "at_least_p99")
HISTOGRAM_BINS = 48
DENSITY_BINS = 55
ACF_MAX_LAG = 48
EXTREME_PM25_LIMIT = 500.
WIND_SPEED_EDGES = (-np.inf, 1., 2., 3., 5., np.inf)
WIND_SPEED_LABELS = ("0-1", "1-2", "2-3", "3-5", ">5")
CORRELATION_COLUMNS = (
    *("hour_sin", "hour_cos", "month_sin", "month_cos"),
    "pm25_lag_0h", "pm25_lag_1h", "pm25_lag_6h", "pm25_lag_24h",
    "temp", "pres", "dewp", "rain", "wspm",
    *COMPONENT_COLUMNS,
)


def describe_numeric(values: pd.Series) -> dict:
    present = values.dropna()
    if present.empty:
        return {"observed": 0, "missing": len(values), "distinct": 0, "histogram": None}
    p01, q1, median, q3, p90, p99 = present.quantile([.01, .25, .5, .75, .9, .99])
    iqr = q3 - q1
    counts, edges = np.histogram(present, bins=HISTOGRAM_BINS)
    if counts.sum() != len(present):
        raise ValueError("Histogram counts disagree with the observed values.")
    moments = [present.std(), present.skew(), present.kurt()]
    sd, skewness, kurtosis = [float(value) if np.isfinite(value) else None for value in moments]
    return {
        "observed": len(present), "missing": len(values) - len(present),
        "distinct": int(present.nunique()),
        "min": float(present.min()), "p01": float(p01), "q1": float(q1), "median": float(median),
        "q3": float(q3), "p90": float(p90), "p99": float(p99), "max": float(present.max()),
        "mean": float(present.mean()), "sd": sd, "skewness": skewness, "excess_kurtosis": kurtosis,
        "below_iqr_fence": int(present.lt(q1 - 1.5 * iqr).sum()),
        "above_iqr_fence": int(present.gt(q3 + 1.5 * iqr).sum()),
        "histogram": {"counts": counts.tolist(), "edges": edges.tolist()},
    }


def pm25_box(station: str, values: pd.Series) -> dict:
    q1, median, q3 = values.quantile([.25, .5, .75])
    iqr = q3 - q1
    inlier = values.between(q1 - 1.5 * iqr, q3 + 1.5 * iqr)
    return {
        "label": station, "n": len(values), "q1": float(q1), "med": float(median), "q3": float(q3),
        "whislo": float(values[inlier].min()), "whishi": float(values[inlier].max()),
        "outside": int((~inlier).sum()),
    }


def density(x: pd.Series, y: pd.Series, limits: tuple[float, float], x_limits: tuple[float, float] | None = None) -> dict:
    counts, x_edges, y_edges = np.histogram2d(x, y, bins=DENSITY_BINS, range=(x_limits or limits, limits))
    if counts.sum() != len(x):
        raise ValueError("Density bins do not cover every scored pair.")
    return {
        "count": len(x), "counts": counts.astype(int).tolist(),
        "x_edges": x_edges.tolist(), "y_edges": y_edges.tolist(),
    }


def hourly_wide(raw: pd.DataFrame) -> pd.DataFrame:
    """Arrange PM2.5 as one column per station on the complete hourly calendar."""
    wide = raw.pivot(index="time", columns="station", values="pm25").sort_index()
    return wide.reindex(pd.date_range(wide.index.min(), wide.index.max(), freq="h"))


def pm25_autocorrelation(wide: pd.DataFrame, model_lags: tuple[int, ...]) -> dict:
    """Pearson autocorrelation of each station on the hours where both values are measured."""
    by_station = {
        station: [float(wide[station].autocorr(lag)) for lag in range(ACF_MAX_LAG + 1)]
        for station in wide.columns
    }
    mean = np.mean(list(by_station.values()), axis=0)
    return {
        "max_lag": ACF_MAX_LAG, "model_lags": [lag for lag in model_lags if lag > 0],
        "by_station": by_station, "mean": mean.tolist(),
    }


def feature_correlations(frame: pd.DataFrame) -> dict:
    """Pearson correlations between the numeric inputs of the network configuration."""
    scored = frame.dropna(subset=[OBSERVED_COLUMN])
    matrix = scored[list(CORRELATION_COLUMNS)].corr()
    if matrix.isna().to_numpy().any():
        raise ValueError("A feature correlation could not be computed.")
    return {"rows": len(scored), "columns": list(CORRELATION_COLUMNS), "matrix": matrix.to_numpy().tolist()}


def extreme_values(raw: pd.DataFrame, wide: pd.DataFrame, fence: float) -> dict:
    """Check whether the highest PM2.5 values are supported by neighbouring measurements."""
    previous = wide.shift(1)
    others = pd.DataFrame({station: wide.drop(columns=station).median(axis=1) for station in wide.columns})
    supported = previous.ge(fence) | others.ge(fence)

    def count(mask: pd.DataFrame) -> dict:
        return {"cases": int(mask.to_numpy().sum()), "supported": int((mask & supported).to_numpy().sum())}

    stacked = wide.stack()
    time, station = stacked.idxmax()
    weather = raw.dropna(subset=["dewp", "temp"])
    return {
        "fence": fence, "limit": EXTREME_PM25_LIMIT,
        "above_fence": count(wide.gt(fence)), "above_limit": count(wide.ge(EXTREME_PM25_LIMIT)),
        "maximum": {
            "value": float(stacked.max()), "station": station, "time": time.isoformat(timespec="minutes"),
            "previous_hour": None if pd.isna(previous.at[time, station]) else float(previous.at[time, station]),
            "other_stations_median": None if pd.isna(others.at[time, station]) else float(others.at[time, station]),
        },
        "impossible": {
            "pm25_non_positive": int(raw["pm25"].le(0).sum()),
            "rain_negative": int(raw["rain"].lt(0).sum()),
            "wind_speed_negative": int(raw["wspm"].lt(0).sum()),
            "dew_point_above_temperature": int(weather["dewp"].gt(weather["temp"]).sum()),
        },
    }


def event_shares(events: pd.Series, groups: pd.Series) -> dict:
    return {str(name): float(share) for name, share in events.groupby(groups, observed=True).mean().items()}


def episode_lengths(wide: pd.DataFrame, threshold: float) -> list[int]:
    """Length in hours of each uninterrupted stretch at or above the threshold, station by station."""
    lengths: list[int] = []
    for station in wide.columns:
        above = wide[station].ge(threshold)
        stretches = above.ne(above.shift()).cumsum()
        lengths += above.groupby(stretches).sum().loc[lambda hours: hours > 0].astype(int).tolist()
    return lengths


def target_balance(scored: pd.DataFrame, wide: pd.DataFrame, threshold: float) -> dict:
    """How rare the events to be anticipated are, and when and where they happen."""
    target = scored[OBSERVED_COLUMN]
    events = target.ge(threshold)
    target_time = pd.to_datetime(scored["target_time"])
    measured = scored["pm25_lag_0h"].notna()

    def at_issuance(mask: pd.Series) -> dict:
        return {"cases": int(mask.sum()), "events": int(events[mask].sum()), "share": float(events[mask].mean())}

    lengths = episode_lengths(wide, threshold)
    return {
        "threshold": threshold, "cases": len(scored), "events": int(events.sum()), "share": float(events.mean()),
        "mean": float(target.mean()), "median": float(target.median()), "skewness": float(target.skew()),
        "log_skewness": float(np.log(target).skew()),
        "by_month": {str(month): float(share) for month, share in events.groupby(target_time.dt.month).mean().items()},
        "by_hour": {str(hour): float(share) for hour, share in events.groupby(target_time.dt.hour).mean().items()},
        "by_station": event_shares(events, scored["station"]),
        "below_at_issuance": at_issuance(measured & scored["pm25_lag_0h"].lt(threshold)),
        "above_at_issuance": at_issuance(measured & scored["pm25_lag_0h"].ge(threshold)),
        "episodes": {
            "count": len(lengths), "median_hours": float(np.median(lengths)),
            "share_6h": float(np.mean([length >= 6 for length in lengths])), "longest": max(lengths),
        },
    }


def event_conditions(scored: pd.DataFrame, threshold: float) -> dict:
    """Share of events six hours later under the weather observed at issuance."""
    events = scored[OBSERVED_COLUMN].ge(threshold)
    bands = pd.cut(scored["wspm"], WIND_SPEED_EDGES, labels=WIND_SPEED_LABELS)
    speed = events.groupby(bands, observed=True).agg(["size", "mean"])
    rain = scored["rain"]
    return {
        "wind_speed": [
            {"band": str(band), "cases": int(row["size"]), "share": float(row["mean"])} for band, row in speed.iterrows()
        ],
        "wind_direction": event_shares(events, scored["wind_direction"]),
        "rain": {"wet": float(events[rain.gt(0)].mean()), "dry": float(events[rain.eq(0)].mean())},
    }


def analyze_development(
    rows: Iterable[dict[str, str]], frame: pd.DataFrame,
    quality: DataSummary, exploration: ExplorationSummary, config: ProjectConfig,
) -> dict:
    cutoff = datetime.combine(config.test_start, time.min)
    records = [
        (row["station"], timestamp, pm25_value(row["PM2.5"]), *read_weather(row))
        for row in rows
        if (timestamp := observation_time(row)) < cutoff
    ]
    raw = pd.DataFrame.from_records(records, columns=("station", "time", "pm25", *WEATHER_COLUMNS))
    observed_pm25 = raw.dropna(subset=["pm25"])
    if len(raw) != exploration["development_rows"] or len(observed_pm25) != exploration["overall"]["observed"]:
        raise ValueError("The development profile disagrees with the data quality audit.")
    missingness = quality["development_pm25_missing"]["by_station_month"]
    stations = sorted(missingness)
    months = sorted(quality["development_pm25_missing"]["by_month"])
    missing_cells = [[missingness[station].get(month) for month in months] for station in stations]
    missing_count = sum(cell["missing_count"] for row in missing_cells for cell in row if cell is not None)
    if missing_count != len(raw) - len(observed_pm25):
        raise ValueError("Station-month missing counts disagree with the raw development rows.")
    if len(exploration["station_pairs"]) != len(stations) * (len(stations) - 1) // 2:
        raise ValueError("The exploration does not cover every station pair.")

    # The components of the other stations, as the models receive them, estimated here on the development rows.
    reduce = fit_components(
        frame.dropna(subset=[OBSERVED_COLUMN]), [name for name in frame if name.startswith(STATION_PREFIX)],
    )
    frame = frame.assign(**reduce(frame))
    predictors = ("pm25_lag_0h", COMPONENT_COLUMNS[0])
    pairs = frame.dropna(subset=[OBSERVED_COLUMN, *predictors])
    if pairs.empty:
        raise ValueError("No complete development pairs are available for the bivariate plots.")
    limits = (0., max(1., float(pairs[[OBSERVED_COLUMN, predictors[0]]].max().max())))
    component = pairs[predictors[1]]
    component_limits = (float(component.min()), float(component.max()))
    wind_counts = raw["wind_direction"].fillna("(missing)").value_counts(sort=False).sort_index()
    numeric = {
        **{name: describe_numeric(raw[name]) for name in ("pm25", *WEATHER_COLUMNS[:-1])},
        OBSERVED_COLUMN: describe_numeric(frame[OBSERVED_COLUMN]),
    }
    wide = hourly_wide(raw)
    pm25_summary = numeric["pm25"]
    upper_fence = pm25_summary["q3"] + 1.5 * (pm25_summary["q3"] - pm25_summary["q1"])
    scored = frame.dropna(subset=[OBSERVED_COLUMN])
    threshold = numeric[OBSERVED_COLUMN]["p90"]
    return {
        "archive_sha256": STATION_ARCHIVE_SHA256,
        "test_start": config.test_start.isoformat(),
        "horizon_hours": config.horizon_hours,
        "target_balance": target_balance(scored, wide, threshold),
        "conditions": event_conditions(scored, threshold),
        "development_rows": len(raw), "development_candidates": len(frame),
        "numeric": numeric,
        "categorical_distinct": {
            "wind_direction": int(raw["wind_direction"].nunique()), "station": int(raw["station"].nunique()),
        },
        "autocorrelation": pm25_autocorrelation(wide, config.pm25_lags),
        "feature_correlation": feature_correlations(frame),
        "extremes": extreme_values(raw, wide, upper_fence),
        "station_boxes": [pm25_box(name, group["pm25"]) for name, group in observed_pm25.groupby("station")],
        "wind_counts": {name: int(count) for name, count in wind_counts.items()},
        "stations": stations, "months": months, "missing_cells": missing_cells,
        "station_pairs": exploration["station_pairs"],
        "bivariate": {
            predictors[0]: density(pairs[predictors[0]], pairs[OBSERVED_COLUMN], limits),
            predictors[1]: density(component, pairs[OBSERVED_COLUMN], limits, component_limits),
        },
    }


def forecast_metrics(frame: pd.DataFrame, model: str) -> dict:
    truth = frame[OBSERVED_COLUMN].to_numpy()
    errors = frame[model].to_numpy() - truth
    if not len(truth):
        return {"n": 0, "mae": None, "rmse": None, "bias": None, "r2": None, "negative": 0, "min_prediction": None}
    total_variation = float(np.square(truth - truth.mean()).sum())
    return {
        "n": len(truth), **score_errors(errors), "bias": float(errors.mean()),
        "r2": float(1 - np.square(errors).sum() / total_variation) if total_variation > 0 else None,
        "negative": int(frame[model].lt(0).sum()), "min_prediction": float(frame[model].min()),
    }


def paired_metrics(frame: pd.DataFrame, columns: tuple[str, ...]) -> dict:
    return {model: forecast_metrics(frame, model) for model in columns}


def missing_target_context(predictions: pd.DataFrame, thresholds: dict[str, float]) -> dict:
    """Compare the other stations' PM2.5 at the target hour between measured and missing test targets.

    The unmeasured value stays unknown: the other stations only describe the conditions of that hour.
    """
    observed = predictions[OBSERVED_COLUMN]
    wide = predictions.pivot(index="target_time", columns="station", values=OBSERVED_COLUMN)
    context = pd.DataFrame(
        {station: wide.drop(columns=station).median(axis=1) for station in wide.columns}
    ).stack()
    keys = pd.MultiIndex.from_frame(predictions[["target_time", "station"]])
    others = pd.Series(context.reindex(keys).to_numpy(), index=predictions.index)
    result = {}
    for label, selected in (("observed", observed.notna()), ("missing", observed.isna())):
        values = others[selected].dropna()
        result[label] = {
            "rows": int(selected.sum()), "with_context": len(values),
            "median": float(values.median()) if len(values) else None,
            "mean": float(values.mean()) if len(values) else None,
            "p90": float(values.quantile(.9)) if len(values) else None,
            "share_from_p90": float(values.ge(thresholds["p90"]).mean()) if len(values) else None,
            "share_from_p99": float(values.ge(thresholds["p99"]).mean()) if len(values) else None,
        }
    return result


def analyze_holdout(
    development: pd.DataFrame, evaluation: HoldoutEvaluation, reference: HoldoutSummary,
) -> dict:
    predictions = evaluation.predictions
    observed = predictions.dropna(subset=[OBSERVED_COLUMN])
    common = observed.dropna(subset=["persistence"])
    if (
        len(predictions) != reference["candidates"]
        or len(observed) != reference["observed_targets"]
        or len(common) != reference["common_rows"]
        or predictions.duplicated(["station", "target_time"]).any()
    ):
        raise ValueError("The forecast rows do not match the saved holdout evaluation.")
    overall = paired_metrics(observed, MODEL_COLUMNS)
    overlap = paired_metrics(common, (*MODEL_COLUMNS, "persistence"))
    for results, cohort in ((overall, "overall"), (overlap, "common")):
        for model, result in results.items():
            if model == "persistence":
                expected = reference["persistence"]
            else:
                family, scope = model.split("_")
                expected = reference[family][cohort][scope]
            if any(not isclose(result[key], expected[key], abs_tol=1e-8) for key in ("mae", "rmse")):
                raise ValueError(f"{model} disagrees with the saved holdout {cohort} metrics.")

    training = select_holdout_training(development, predictions["forecast_time"].min())
    p90, p99 = map(float, training[OBSERVED_COLUMN].quantile([.9, .99]))
    bands = np.select(
        [observed[OBSERVED_COLUMN].lt(p90), observed[OBSERVED_COLUMN].lt(p99)],
        BANDS[:2],
        default=BANDS[-1],
    )
    groupings = {
        "station": observed["station"],
        "month": observed["target_time"].dt.strftime("%Y-%m"),
        "band": bands,
    }
    groups = {}
    for name, keys in groupings.items():
        groups[name] = [
            {"group": str(label), "n": len(group), "metrics": paired_metrics(group, MODEL_COLUMNS)}
            for label, group in observed.groupby(keys)
        ]
        if sum(item["n"] for item in groups[name]) != len(observed):
            raise ValueError(f"Holdout grouping {name} lost scored rows.")
    groups["band"].sort(key=lambda group: BANDS.index(group["group"]))
    prediction_limits = observed[[OBSERVED_COLUMN, *MODEL_COLUMNS]]
    limits = (min(0., float(prediction_limits.min().min())), max(1., float(prediction_limits.max().max())))
    residuals = {model: observed[model] - observed[OBSERVED_COLUMN] for model in MODEL_COLUMNS}
    bound = max(float(errors.abs().max()) for errors in residuals.values())
    edges = np.linspace(-max(1., bound), max(1., bound), HISTOGRAM_BINS + 1)
    return {
        "holdout_sha256": holdout_digest(reference),
        "observed_targets": len(observed), "common_rows": len(common),
        "overall": overall, "common": overlap, "groups": groups,
        "thresholds": {"p90": p90, "p99": p99, "training_rows": len(training)},
        "missing_targets": missing_target_context(predictions, {"p90": p90, "p99": p99}),
        "predicted_observed": {
            model: density(observed[OBSERVED_COLUMN], observed[model], limits) for model in MODEL_COLUMNS
        },
        "residuals": {
            "edges": edges.tolist(),
            "counts": {model: np.histogram(errors, bins=edges)[0].tolist() for model, errors in residuals.items()},
        },
    }


def checksum(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_holdout_diagnostics(directory: Path, evaluation: HoldoutEvaluation, summary: dict) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    name = "holdout_predictions.csv.gz"
    with TemporaryDirectory(dir=directory) as temp:
        staged = Path(temp) / name
        with (
            staged.open("wb") as stream,
            gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as compressed,
            TextIOWrapper(compressed, encoding="utf-8", newline="") as output,
        ):
            evaluation.predictions.to_csv(output, index=False, lineterminator="\n", date_format="%Y-%m-%dT%H:%M")
        summary = {**summary, "predictions_sha256": checksum(staged)}
        staged.replace(directory / name)
        write_evaluation(directory / "holdout_diagnostics.json", summary)


def read_analysis(path: Path, expected: dict, command: str) -> dict:
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path}. Run 'uv run --locked pm25 {command}'.") from error
    if not isinstance(result, dict) or any(result.get(key) != value for key, value in expected.items()):
        raise ValueError(f"{path} does not match the current data or settings. Rerun {command}.")
    return result
