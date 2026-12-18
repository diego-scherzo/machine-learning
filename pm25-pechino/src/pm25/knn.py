"""Forecast with the k most similar past hours, giving more weight to the closer ones."""

from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import cast

import numpy as np
import pandas as pd
from sklearn.neighbors import KNeighborsRegressor, NearestNeighbors
from sklearn.pipeline import Pipeline

from pm25.components import fit_inputs
from pm25.config import KnnConfig
from pm25.features import FeatureSummary
from pm25.preprocessing import iter_chronological_folds, make_preprocessor
from pm25.validation import (
    FittedPredict, ValidationForecast, ValidationSummary, read_validation, score_validation,
)

# Numbers of neighbours compared on the validation blocks.
NEIGHBOR_GRID = (10, 25, 50, 100, 200)


class KnnSummary(ValidationSummary):
    parameters: dict[str, int]
    neighbor_search: list[dict]


def fit_knn(training: pd.DataFrame, columns: list[str], *, config: KnnConfig) -> FittedPredict:
    """Weight each neighbour by the inverse of its distance, on the same scaled inputs used by Ridge."""
    inputs, prepare = fit_inputs(training, columns)
    model = Pipeline([
        ("preprocess", make_preprocessor(inputs)),
        ("knn", KNeighborsRegressor(n_neighbors=config.n_neighbors, weights="distance", algorithm="brute", n_jobs=-1)),
    ])
    model.fit(prepare(training), training["target_pm25"])

    def predict(frame: pd.DataFrame) -> np.ndarray:
        return model.predict(prepare(frame))

    return predict


def predict_knn(
    training: pd.DataFrame, validation: pd.DataFrame, columns: list[str], *, config: KnnConfig
) -> np.ndarray:
    return fit_knn(training, columns, config=config)(validation)


def grid_predictions(training: pd.DataFrame, validation: pd.DataFrame, columns: list[str]) -> dict[int, np.ndarray]:
    """Search the neighbours once and reuse them for every k of the grid."""
    names, prepare = fit_inputs(training, columns)
    preprocess = make_preprocessor(names)
    inputs = preprocess.fit_transform(prepare(training))
    queries = preprocess.transform(prepare(validation))
    search = NearestNeighbors(n_neighbors=max(NEIGHBOR_GRID), algorithm="brute", n_jobs=-1).fit(inputs)
    distances, indexes = search.kneighbors(queries)
    targets = training["target_pm25"].to_numpy()
    predictions = {}
    for k in NEIGHBOR_GRID:
        distance, index = distances[:, :k], indexes[:, :k]
        exact = distance == 0
        # A neighbour at distance zero takes all the weight, as in scikit-learn.
        weights = np.where(exact.any(axis=1, keepdims=True), exact.astype(float), 1 / np.where(exact, 1, distance))
        predictions[k] = (weights * targets[index]).sum(axis=1) / weights.sum(axis=1)
    return predictions


def evaluate_knn(
    frame: pd.DataFrame, features: FeatureSummary, *, config: KnnConfig,
    validation_starts: tuple[date, ...], test_start: date,
) -> KnnSummary:
    """Score the configured k like the other models, and compare the grid of k on the same blocks.

    No training error is reported: with distance weights each training row is its own neighbour at distance zero.
    """
    forecasts = []
    losses = {scope: dict.fromkeys(NEIGHBOR_GRID, 0.0) for scope in ("local", "network")}
    rows = 0
    for fold in iter_chronological_folds(frame, validation_starts=validation_starts, test_start=test_start):
        training, validation = frame.loc[fold.train], frame.loc[fold.validation]
        truth = validation["target_pm25"].to_numpy()
        rows += len(truth)
        scores = {}
        for scope in ("local", "network"):
            columns = features[f"{scope}_columns"]
            for k, prediction in grid_predictions(training, validation, columns).items():
                losses[scope][k] += float(np.abs(prediction - truth).sum())
            scores[scope] = predict_knn(training, validation, columns, config=config)
        forecasts.append(ValidationForecast(
            fold=fold, targets=truth, persistence=validation["pm25_lag_0h"].to_numpy(),
            local=scores["local"], network=scores["network"],
        ))
    summary = score_validation(
        forecasts, features, feature_rows=len(frame), validation_starts=validation_starts, test_start=test_start,
    )
    search = [
        {"n_neighbors": k, "local": losses["local"][k] / rows, "network": losses["network"][k] / rows}
        for k in NEIGHBOR_GRID
    ]
    return {**summary, "parameters": asdict(config), "neighbor_search": search}


def read_knn(
    path: Path, *, config: KnnConfig, horizon_hours: int, test_start: date,
    validation_starts: tuple[date, ...], pm25_lags: tuple[int, ...],
) -> KnnSummary:
    return cast(KnnSummary, read_validation(
        path, command="evaluate-knn", horizon_hours=horizon_hours, test_start=test_start,
        validation_starts=validation_starts, pm25_lags=pm25_lags,
        parameters={"parameters": asdict(config)},
    ))


def neighbor_lines(summary: KnnSummary) -> list[str]:
    """Show the validation MAE for each k of the grid."""
    lines = [
        f"k-NN, inverse distance weights: validation MAE by number of neighbours (chosen k={summary['parameters']['n_neighbors']})",
        f"{'k':<6}{'Local':>10}{'Network':>10}",
    ]
    for item in summary["neighbor_search"]:
        lines.append(f"{item['n_neighbors']:<6}{item['local']:>10.3f}{item['network']:>10.3f}")
    return lines
