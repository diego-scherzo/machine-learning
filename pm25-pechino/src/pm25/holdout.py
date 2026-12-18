"""Fit the frozen model configurations and evaluate the final chronological test."""

import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from datetime import datetime, time, timedelta
from functools import partial
from hashlib import sha256
from io import StringIO
from typing import TypedDict

import numpy as np
import pandas as pd

from pm25.boosting import predict_boosting
from pm25.config import ProjectConfig
from pm25.data import STATION_ARCHIVE_SHA256, STATION_CALENDAR_END
from pm25.features import FeatureSummary, collect_observations, write_feature_table
from pm25.forest import predict_forest
from pm25.knn import predict_knn
from pm25.logistic import fit_logistic
from pm25.preprocessing import read_feature_table
from pm25.ridge import predict_ridge
from pm25.targets import ForecastExample, TargetSummary
from pm25.validation import ErrorMetrics, ModelComparison, Predict, compare_errors, score_errors


class HoldoutModelScores(TypedDict):
    overall: ModelComparison
    common: ModelComparison


class HoldoutSummary(TypedDict):
    archive_sha256: str
    test_start: str
    horizon_hours: int
    pm25_lags: list[int]
    ridge_alpha: float
    forest_parameters: dict[str, int | float]
    boosting_parameters: dict[str, int | float]
    knn_parameters: dict[str, int]
    candidates: int
    missing_target_rows: int
    missing_target_values: int
    observed_targets: int
    common_rows: int
    origins_crossing_cutoff: int
    first_forecast: str
    first_target: str
    last_target: str
    last_training_target: str
    training_rows: int
    embargoed_targets: int
    persistence: ErrorMetrics
    ridge: HoldoutModelScores
    forest: HoldoutModelScores
    boosting: HoldoutModelScores
    knn: HoldoutModelScores


@dataclass(frozen=True, slots=True)
class HoldoutEvaluation:
    summary: HoldoutSummary
    paired_errors: pd.DataFrame
    predictions: pd.DataFrame


def holdout_digest(holdout: HoldoutSummary) -> str:
    return sha256(json.dumps(holdout, sort_keys=True, allow_nan=False).encode("utf-8")).hexdigest()


def build_holdout_features(
    rows: Iterable[dict[str, str]], targets: TargetSummary, features: FeatureSummary, config: ProjectConfig,
) -> pd.DataFrame:
    cutoff = datetime.combine(config.test_start, time.min)
    horizon = timedelta(hours=config.horizon_hours)
    earliest_input = cutoff - horizon - timedelta(hours=max(config.pm25_lags))
    observations = collect_observations(rows, start=earliest_input)
    examples = []
    missing_rows = crossings = 0
    for station, series in sorted(observations.items()):
        for issued in sorted(series):
            target_time = issued + horizon
            if not cutoff <= target_time <= STATION_CALENDAR_END:
                continue
            target = series.get(target_time)
            missing_rows += target is None
            crossings += issued < cutoff
            examples.append(ForecastExample(station, issued, target_time, target.pm25 if target else None))
    if (len(examples), missing_rows, crossings) != (
        targets["test_candidates"], targets["test_missing_rows"], targets["origins_crossing_cutoff"],
    ):
        raise ValueError("The final-test keys disagree with the target audit. Rerun build-targets.")
    with StringIO() as table:
        summary = write_feature_table(
            observations, examples, table, horizon_hours=config.horizon_hours, test_start=config.test_start,
            pm25_lags=config.pm25_lags, test_period=True,
        )
        if any(summary[name] != features[name] for name in ("local_columns", "network_columns")):
            raise ValueError("Development and final-test input columns differ. Rerun build-features.")
        table.seek(0)
        return read_feature_table(table, summary)


def predict_holdout(
    predict: Predict, training: pd.DataFrame, test: pd.DataFrame, features: FeatureSummary,
) -> tuple[np.ndarray, np.ndarray]:
    local = predict(training, test, features["local_columns"])
    network = predict(training, test, features["network_columns"])
    if not np.isfinite(local).all() or not np.isfinite(network).all():
        raise ValueError("Every final-test candidate must have a finite model prediction.")
    return local, network


def score_model(
    errors: tuple[np.ndarray, np.ndarray], observed: np.ndarray, common: np.ndarray,
) -> HoldoutModelScores:
    local, network = errors
    return {
        "overall": compare_errors(local[observed], network[observed]),
        "common": compare_errors(local[common], network[common]),
    }


def select_holdout_training(development: pd.DataFrame, first_forecast: pd.Timestamp) -> pd.DataFrame:
    known = development["target_pm25"].notna()
    training = development.loc[known & development["target_time"].lt(first_forecast)]
    if training.empty:
        raise ValueError("No training labels are available before the first final-test forecast.")
    return training


def evaluate_holdout(
    development: pd.DataFrame, test: pd.DataFrame, features: FeatureSummary,
    targets: TargetSummary, config: ProjectConfig,
) -> HoldoutEvaluation:
    cutoff = pd.Timestamp(config.test_start)
    if not development["target_time"].lt(cutoff).all() or not test["target_time"].ge(cutoff).all():
        raise ValueError("Development and test must be disjoint by target time.")
    first_forecast = test["forecast_time"].min()
    training = select_holdout_training(development, first_forecast)
    truth = test["target_pm25"].to_numpy()
    local_pm25 = test["pm25_lag_0h"].to_numpy()
    observed = np.isfinite(truth)
    common = observed & np.isfinite(local_pm25)
    persistence = score_errors(local_pm25[common] - truth[common])
    observed_targets = int(observed.sum())
    ridge_local, ridge_network = predict_holdout(
        partial(predict_ridge, alpha=config.ridge_alpha), training, test, features,
    )
    forest_local, forest_network = predict_holdout(
        partial(predict_forest, config=config.forest), training, test, features,
    )
    boosting_local, boosting_network = predict_holdout(
        partial(predict_boosting, config=config.boosting), training, test, features,
    )
    knn_local, knn_network = predict_holdout(
        partial(predict_knn, config=config.knn), training, test, features,
    )
    # Event probabilities for the alert analysis, from the same training rows as the forecasts.
    logistic_local, logistic_network = (
        fit_logistic(training, features[f"{scope}_columns"])(test) for scope in ("local", "network")
    )
    ridge = ridge_local - truth, ridge_network - truth
    forest = forest_local - truth, forest_network - truth
    boosting = boosting_local - truth, boosting_network - truth
    knn = knn_local - truth, knn_network - truth
    summary: HoldoutSummary = {
        "archive_sha256": STATION_ARCHIVE_SHA256,
        "test_start": config.test_start.isoformat(),
        "horizon_hours": config.horizon_hours,
        "pm25_lags": list(config.pm25_lags),
        "ridge_alpha": config.ridge_alpha,
        "forest_parameters": asdict(config.forest),
        "boosting_parameters": asdict(config.boosting),
        "knn_parameters": asdict(config.knn),
        "candidates": len(test),
        "missing_target_rows": targets["test_missing_rows"],
        "missing_target_values": len(test) - observed_targets - targets["test_missing_rows"],
        "observed_targets": observed_targets,
        "common_rows": int(common.sum()),
        "origins_crossing_cutoff": int(test["forecast_time"].lt(cutoff).sum()),
        "first_forecast": first_forecast.isoformat(timespec="minutes"),
        "first_target": test["target_time"].min().isoformat(timespec="minutes"),
        "last_target": test["target_time"].max().isoformat(timespec="minutes"),
        "last_training_target": training["target_time"].max().isoformat(timespec="minutes"),
        "training_rows": len(training),
        "embargoed_targets": int(development["target_pm25"].count()) - len(training),
        "persistence": persistence,
        "ridge": score_model(ridge, observed, common),
        "forest": score_model(forest, observed, common),
        "boosting": score_model(boosting, observed, common),
        "knn": score_model(knn, observed, common),
    }
    paired = test.loc[observed, ["station", "target_time"]].assign(
        ridge=np.abs(ridge[1][observed]) - np.abs(ridge[0][observed]),
        forest=np.abs(forest[1][observed]) - np.abs(forest[0][observed]),
        boosting=np.abs(boosting[1][observed]) - np.abs(boosting[0][observed]),
        knn=np.abs(knn[1][observed]) - np.abs(knn[0][observed]),
    )
    predictions = test[["station", "forecast_time", "target_time", "target_pm25"]].assign(
        persistence=local_pm25, ridge_local=ridge_local, ridge_network=ridge_network,
        forest_local=forest_local, forest_network=forest_network,
        boosting_local=boosting_local, boosting_network=boosting_network,
        knn_local=knn_local, knn_network=knn_network,
        logistic_local=logistic_local, logistic_network=logistic_network,
    )
    return HoldoutEvaluation(summary, paired, predictions)


def read_holdout(config: ProjectConfig) -> HoldoutSummary:
    path = config.holdout_summary
    rerun = "Run 'uv run --locked pm25 evaluate-test'."
    try:
        summary = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path}. {rerun}") from error
    expected = {
        "archive_sha256": STATION_ARCHIVE_SHA256,
        "test_start": config.test_start.isoformat(),
        "horizon_hours": config.horizon_hours,
        "pm25_lags": list(config.pm25_lags),
        "ridge_alpha": config.ridge_alpha,
        "forest_parameters": asdict(config.forest),
        "boosting_parameters": asdict(config.boosting),
        "knn_parameters": asdict(config.knn),
    }
    if not isinstance(summary, dict) or any(summary.get(name) != value for name, value in expected.items()):
        raise ValueError(f"{path} does not match the final-test settings. {rerun}")
    return summary
