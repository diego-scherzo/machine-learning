"""Fit a random forest on the model inputs, leaving missing measurements to the trees."""

from dataclasses import asdict
from datetime import date
from functools import partial
from pathlib import Path
from typing import cast

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from pm25.config import ForestConfig
from pm25.components import fit_inputs
from pm25.features import FeatureSummary
from pm25.preprocessing import WIND_DIRECTION
from pm25.validation import FittedPredict, ValidationSummary, evaluate_validation, read_validation


class ForestSummary(ValidationSummary):
    parameters: dict[str, int | float]


def fit_forest(training: pd.DataFrame, columns: list[str], *, config: ForestConfig) -> FittedPredict:
    inputs, prepare = fit_inputs(training, columns)
    numeric = [column for column in inputs if column != WIND_DIRECTION]
    model = Pipeline([
        ("preprocess", ColumnTransformer([
            ("numeric", "passthrough", numeric),
            ("wind", OneHotEncoder(handle_unknown="ignore", sparse_output=False), [WIND_DIRECTION]),
        ])),
        ("forest", RandomForestRegressor(n_jobs=-1, **asdict(config))),
    ])
    model.fit(prepare(training), training["target_pm25"])
    # Predict on one core: the trees are then summed in a fixed order and a rerun gives the same bits.
    model.named_steps["forest"].n_jobs = 1

    def predict(frame: pd.DataFrame) -> np.ndarray:
        return model.predict(prepare(frame))

    return predict


def predict_forest(
    training: pd.DataFrame, validation: pd.DataFrame, columns: list[str], *, config: ForestConfig
) -> np.ndarray:
    return fit_forest(training, columns, config=config)(validation)


def evaluate_forest(
    frame: pd.DataFrame, features: FeatureSummary, *, config: ForestConfig,
    validation_starts: tuple[date, ...], test_start: date,
) -> ForestSummary:
    summary = evaluate_validation(
        frame, features, partial(fit_forest, config=config),
        validation_starts=validation_starts, test_start=test_start,
    )
    return {**summary, "parameters": asdict(config)}


def read_forest(
    path: Path, *, config: ForestConfig, horizon_hours: int, test_start: date,
    validation_starts: tuple[date, ...], pm25_lags: tuple[int, ...],
) -> ForestSummary:
    return cast(ForestSummary, read_validation(
        path, command="evaluate-forest", horizon_hours=horizon_hours, test_start=test_start,
        validation_starts=validation_starts, pm25_lags=pm25_lags,
        parameters={"parameters": asdict(config)},
    ))
