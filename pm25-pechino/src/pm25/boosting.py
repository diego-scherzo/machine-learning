"""Fit histogram-based gradient boosting on the raw model inputs."""

from dataclasses import asdict
from datetime import date
from functools import partial
from pathlib import Path
from typing import cast

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from pm25.config import BoostingConfig
from pm25.components import fit_inputs
from pm25.features import FeatureSummary
from pm25.preprocessing import WIND_DIRECTION
from pm25.validation import FittedPredict, ValidationSummary, evaluate_validation, read_validation


class BoostingSummary(ValidationSummary):
    parameters: dict[str, int | float]


def fit_boosting(training: pd.DataFrame, columns: list[str], *, config: BoostingConfig) -> FittedPredict:
    _, prepare = fit_inputs(training, columns)
    training_inputs = prepare(training).copy()
    wind = training_inputs[WIND_DIRECTION].astype("category")
    training_inputs[WIND_DIRECTION] = wind
    wind_dtype = wind.dtype
    model = HistGradientBoostingRegressor(
        loss="squared_error", categorical_features="from_dtype", early_stopping=False, **asdict(config),
    )
    model.fit(training_inputs, training["target_pm25"])

    def predict(frame: pd.DataFrame) -> np.ndarray:
        inputs = prepare(frame).copy()
        inputs[WIND_DIRECTION] = inputs[WIND_DIRECTION].astype(wind_dtype)
        return model.predict(inputs)

    return predict


def predict_boosting(
    training: pd.DataFrame, validation: pd.DataFrame, columns: list[str], *, config: BoostingConfig
) -> np.ndarray:
    return fit_boosting(training, columns, config=config)(validation)


def evaluate_boosting(
    frame: pd.DataFrame, features: FeatureSummary, *, config: BoostingConfig,
    validation_starts: tuple[date, ...], test_start: date,
) -> BoostingSummary:
    summary = evaluate_validation(
        frame, features, partial(fit_boosting, config=config),
        validation_starts=validation_starts, test_start=test_start,
    )
    return {**summary, "parameters": asdict(config)}


def read_boosting(
    path: Path, *, config: BoostingConfig, horizon_hours: int, test_start: date,
    validation_starts: tuple[date, ...], pm25_lags: tuple[int, ...],
) -> BoostingSummary:
    return cast(BoostingSummary, read_validation(
        path, command="evaluate-boosting", horizon_hours=horizon_hours, test_start=test_start,
        validation_starts=validation_starts, pm25_lags=pm25_lags,
        parameters={"parameters": asdict(config)},
    ))
