"""Compare matched Ridge forecasts within the development period."""

from datetime import date
from functools import partial
from pathlib import Path
from typing import cast

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline

from pm25.features import FeatureSummary
from pm25.preprocessing import make_preprocessor
from pm25.validation import ValidationSummary, evaluate_validation, read_validation


class RidgeSummary(ValidationSummary):
    alpha: float


def predict_ridge(
    training: pd.DataFrame, validation: pd.DataFrame, columns: list[str], *, alpha: float
) -> np.ndarray:
    model = Pipeline([
        ("preprocess", make_preprocessor(columns)),
        ("ridge", Ridge(alpha=alpha)),
    ])
    model.fit(training[columns], training["target_pm25"])
    return model.predict(validation[columns])


def evaluate_ridge(
    frame: pd.DataFrame, features: FeatureSummary, *, alpha: float,
    validation_starts: tuple[date, ...], test_start: date,
) -> RidgeSummary:
    summary = evaluate_validation(
        frame, features, partial(predict_ridge, alpha=alpha),
        validation_starts=validation_starts, test_start=test_start,
    )
    return {**summary, "alpha": alpha}


def read_ridge(
    path: Path, *, alpha: float, horizon_hours: int, test_start: date,
    validation_starts: tuple[date, ...], pm25_lags: tuple[int, ...],
) -> RidgeSummary:
    return cast(RidgeSummary, read_validation(
        path, command="evaluate-ridge", horizon_hours=horizon_hours, test_start=test_start,
        validation_starts=validation_starts, pm25_lags=pm25_lags, parameters={"alpha": alpha},
    ))
