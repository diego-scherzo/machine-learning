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
from pm25.data import STATION_ARCHIVE_SHA256, observation_time, pm25_value
from pm25.data_checks import DataSummary
from pm25.exploration import ExplorationSummary
from pm25.features import WEATHER_COLUMNS, read_weather
from pm25.holdout import HoldoutEvaluation, HoldoutSummary, holdout_digest, select_holdout_training
from pm25.validation import score_errors, write_evaluation


MODEL_COLUMNS = ("ridge_local", "ridge_network", "boosting_local", "boosting_network")
OBSERVED_COLUMN = "target_pm25"
BANDS = ("below_p90", "p90_to_p99", "at_least_p99")
HISTOGRAM_BINS = 48
DENSITY_BINS = 55


def describe_numeric(values: pd.Series) -> dict:
    present = values.dropna()
    if present.empty:
        return {"observed": 0, "missing": len(values), "histogram": None}
    p01, q1, median, q3, p90, p99 = present.quantile([.01, .25, .5, .75, .9, .99])
    iqr = q3 - q1
    counts, edges = np.histogram(present, bins=HISTOGRAM_BINS)
    if counts.sum() != len(present):
        raise ValueError("Histogram counts disagree with the observed values.")
    moments = [present.std(), present.skew(), present.kurt()]
    sd, skewness, kurtosis = [float(value) if np.isfinite(value) else None for value in moments]
    return {
        "observed": len(present), "missing": len(values) - len(present),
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


def density(x: pd.Series, y: pd.Series, limits: tuple[float, float]) -> dict:
    counts, x_edges, y_edges = np.histogram2d(x, y, bins=DENSITY_BINS, range=(limits, limits))
    if counts.sum() != len(x):
        raise ValueError("Density bins do not cover every scored pair.")
    return {
        "count": len(x), "counts": counts.astype(int).tolist(),
        "x_edges": x_edges.tolist(), "y_edges": y_edges.tolist(),
    }


def analyze_development(
    rows: Iterable[dict[str, str]], frame: pd.DataFrame,
    quality: DataSummary, exploration: ExplorationSummary, config: ProjectConfig,
) -> dict:
    cutoff = datetime.combine(config.test_start, time.min)
    records = [
        (row["station"], pm25_value(row["PM2.5"]), *read_weather(row))
        for row in rows
        if observation_time(row) < cutoff
    ]
    raw = pd.DataFrame.from_records(records, columns=("station", "pm25", *WEATHER_COLUMNS))
    observed_pm25 = raw.dropna(subset=["pm25"])
    if len(raw) != exploration["development_rows"] or len(observed_pm25) != exploration["overall"]["observed"]:
        raise ValueError("The additional exploration disagrees with the development audit.")
    missingness = quality["development_pm25_missing"]["by_station_month"]
    stations = sorted(missingness)
    months = sorted(quality["development_pm25_missing"]["by_month"])
    missing_cells = [[missingness[station].get(month) for month in months] for station in stations]
    missing_count = sum(cell["missing_count"] for row in missing_cells for cell in row if cell is not None)
    if missing_count != len(raw) - len(observed_pm25):
        raise ValueError("Station-month missing counts disagree with the raw development rows.")
    if len(exploration["station_pairs"]) != len(stations) * (len(stations) - 1) // 2:
        raise ValueError("The exploration does not cover every station pair.")

    predictors = ("pm25_lag_0h", "other_pm25_median")
    pairs = frame.dropna(subset=[OBSERVED_COLUMN, *predictors])
    if pairs.empty:
        raise ValueError("No complete development pairs are available for the bivariate plots.")
    limits = (0., max(1., float(pairs[[OBSERVED_COLUMN, *predictors]].max().max())))
    wind_counts = raw["wind_direction"].fillna("(missing)").value_counts(sort=False).sort_index()
    return {
        "archive_sha256": STATION_ARCHIVE_SHA256,
        "test_start": config.test_start.isoformat(),
        "horizon_hours": config.horizon_hours,
        "development_rows": len(raw), "development_candidates": len(frame),
        "numeric": {
            **{name: describe_numeric(raw[name]) for name in ("pm25", *WEATHER_COLUMNS[:-1])},
            OBSERVED_COLUMN: describe_numeric(frame[OBSERVED_COLUMN]),
        },
        "station_boxes": [pm25_box(name, group["pm25"]) for name, group in observed_pm25.groupby("station")],
        "wind_counts": {name: int(count) for name, count in wind_counts.items()},
        "stations": stations, "months": months, "missing_cells": missing_cells,
        "station_pairs": exploration["station_pairs"],
        "bivariate": {name: density(pairs[name], pairs[OBSERVED_COLUMN], limits) for name in predictors},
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
