"""Score two input configurations on matched chronological validation cases."""

import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from math import fsum
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NotRequired, TypedDict

import numpy as np
import pandas as pd

from pm25.data import STATION_ARCHIVE_SHA256
from pm25.features import FeatureSummary
from pm25.preprocessing import ChronologicalFold, iter_chronological_folds


# The families compared in the project, in the order used by every table and figure.
MODEL_FAMILIES = ("ridge", "forest", "boosting", "knn")


class ErrorMetrics(TypedDict):
    mae: float
    rmse: float


class ModelComparison(TypedDict):
    local: ErrorMetrics
    network: ErrorMetrics
    mae_change: float


class TrainingMAE(TypedDict):
    local: float
    network: float


class ModelFold(ModelComparison):
    start: str
    end_exclusive: str
    training_rows: int
    validation_rows: int
    common_rows: int
    training_mae: NotRequired[TrainingMAE]


class PersistenceComparison(ModelComparison):
    rows: int
    persistence: ErrorMetrics


class ValidationSummary(TypedDict):
    archive_sha256: str
    test_start: str
    horizon_hours: int
    pm25_lags: list[int]
    validation_starts: list[str]
    feature_rows: int
    folds: list[ModelFold]
    overall: ModelComparison
    training_mae: NotRequired[TrainingMAE]
    common_with_persistence: PersistenceComparison


type Predict = Callable[[pd.DataFrame, pd.DataFrame, list[str]], np.ndarray]
type FittedPredict = Callable[[pd.DataFrame], np.ndarray]
type Fit = Callable[[pd.DataFrame, list[str]], FittedPredict]


@dataclass(frozen=True, slots=True)
class ValidationForecast:
    fold: ChronologicalFold
    targets: np.ndarray
    persistence: np.ndarray
    local: np.ndarray
    network: np.ndarray
    training_mae: TrainingMAE | None = None


def score_errors(errors: np.ndarray) -> ErrorMetrics:
    if not errors.size or not np.isfinite(errors).all():
        raise ValueError("Scoring requires at least one error and all errors must be finite.")
    return {
        "mae": float(np.abs(errors).mean()),
        "rmse": float(np.sqrt(np.square(errors).mean())),
    }


def compare_errors(local_errors: np.ndarray, network_errors: np.ndarray) -> ModelComparison:
    local = score_errors(local_errors)
    network = score_errors(network_errors)
    return {"local": local, "network": network, "mae_change": network["mae"] - local["mae"]}


def score_validation(
    forecasts: Iterable[ValidationForecast], features: FeatureSummary, *,
    feature_rows: int,
    validation_starts: tuple[date, ...], test_start: date,
) -> ValidationSummary:
    """Pool per-case errors from matched chronological validation forecasts."""
    folds: list[ModelFold] = []
    fold_errors: list[np.ndarray] = []
    for forecast in forecasts:
        fold = forecast.fold
        local_errors = forecast.local - forecast.targets
        network_errors = forecast.network - forecast.targets
        persistence_errors = forecast.persistence - forecast.targets
        fold_errors.append(np.column_stack((local_errors, network_errors, persistence_errors)))
        folds.append({
            "start": fold.start.isoformat(),
            "end_exclusive": fold.end_exclusive.isoformat(),
            "training_rows": int(fold.train.sum()),
            "validation_rows": len(forecast.targets),
            "common_rows": int((~np.isnan(forecast.persistence)).sum()),
            **compare_errors(local_errors, network_errors),
        })
        if forecast.training_mae is not None:
            folds[-1]["training_mae"] = forecast.training_mae

    local_errors, network_errors, persistence_errors = np.concatenate(fold_errors).T
    common = ~np.isnan(persistence_errors)
    result: ValidationSummary = {
        "archive_sha256": STATION_ARCHIVE_SHA256,
        "test_start": test_start.isoformat(),
        "horizon_hours": features["horizon_hours"],
        "pm25_lags": features["pm25_lags"],
        "validation_starts": [start.isoformat() for start in validation_starts],
        "feature_rows": feature_rows,
        "folds": folds,
        "overall": compare_errors(local_errors, network_errors),
        "common_with_persistence": {
            "rows": int(common.sum()),
            "persistence": score_errors(persistence_errors[common]),
            **compare_errors(local_errors[common], network_errors[common]),
        },
    }
    if all("training_mae" in fold for fold in folds):
        # A row can recur in expanding windows. Weight each fit's MAE by its row count.
        total = sum(fold["training_rows"] for fold in folds)
        result["training_mae"] = {
            "local": fsum(fold["training_rows"] * fold["training_mae"]["local"] for fold in folds) / total,
            "network": fsum(fold["training_rows"] * fold["training_mae"]["network"] for fold in folds) / total,
        }
    return result


def evaluate_validation(
    frame: pd.DataFrame, features: FeatureSummary, fit: Fit, *,
    validation_starts: tuple[date, ...], test_start: date,
) -> ValidationSummary:
    """Train both configurations on identical rows and score matched forecasts."""
    def forecasts():
        for fold in iter_chronological_folds(frame, validation_starts=validation_starts, test_start=test_start):
            training = frame.loc[fold.train]
            validation = frame.loc[fold.validation]
            local = fit(training, features["local_columns"])
            network = fit(training, features["network_columns"])
            training_targets = training["target_pm25"].to_numpy()
            yield ValidationForecast(
                fold=fold, targets=validation["target_pm25"].to_numpy(),
                persistence=validation["pm25_lag_0h"].to_numpy(),
                local=local(validation),
                network=network(validation),
                training_mae={
                    "local": score_errors(local(training) - training_targets)["mae"],
                    "network": score_errors(network(training) - training_targets)["mae"],
                },
            )

    return score_validation(
        forecasts(), features, feature_rows=len(frame), validation_starts=validation_starts, test_start=test_start,
    )


def write_evaluation(path: Path, summary: Mapping[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temp_dir:
        staged = Path(temp_dir) / path.name
        staged.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        staged.replace(path)


def read_validation(
    path: Path, *, command: str, horizon_hours: int, test_start: date,
    validation_starts: tuple[date, ...], pm25_lags: tuple[int, ...],
    parameters: Mapping[str, object],
) -> ValidationSummary:
    rerun = f"Run 'uv run --locked pm25 {command}'."
    try:
        summary = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path}. {rerun}") from error
    expected = {
        "archive_sha256": STATION_ARCHIVE_SHA256,
        "test_start": test_start.isoformat(),
        "horizon_hours": horizon_hours,
        "validation_starts": [start.isoformat() for start in validation_starts],
        "pm25_lags": list(pm25_lags),
        **parameters,
    }
    if not isinstance(summary, dict) or any(summary.get(name) != value for name, value in expected.items()):
        raise ValueError(f"{path} does not match the validation settings. {rerun}")
    return summary
