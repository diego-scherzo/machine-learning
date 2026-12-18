"""Search Ridge and boosting settings on the chronological validation blocks only."""

from collections.abc import Iterable
from dataclasses import asdict
from itertools import product
from math import isclose

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from pm25.boosting import BoostingSummary
from pm25.components import fit_inputs
from pm25.config import ProjectConfig
from pm25.features import FeatureSummary
from pm25.preprocessing import WIND_DIRECTION, iter_chronological_folds
from pm25.ridge import RidgeSummary, fit_ridge
from pm25.sensitivity import validation_settings


RIDGE_ALPHAS = (0.01, 0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0)
LEARNING_RATES = (0.05, 0.1, 0.2)
LEAF_LIMITS = (15, 31, 63)
ITERATION_CHECKPOINTS = (25, 50, 100, 150, 200, 300, 500)
SCOPES = ("local", "network")


class ErrorSums:
    """Accumulate absolute and squared errors so that pooled metrics weight every case equally."""

    def __init__(self) -> None:
        self.rows = 0
        self.absolute = 0.0
        self.squared = 0.0
        self.by_fold: list[float] = []

    def add_fold(self, errors: np.ndarray) -> None:
        if not np.isfinite(errors).all():
            raise ValueError("Search errors must be finite.")
        self.rows += len(errors)
        self.absolute += float(np.abs(errors).sum())
        self.squared += float(np.square(errors).sum())
        self.by_fold.append(float(np.abs(errors).mean()))

    @property
    def mae(self) -> float:
        return self.absolute / self.rows

    @property
    def rmse(self) -> float:
        return float(np.sqrt(self.squared / self.rows))


def summarize(validation: ErrorSums, training: ErrorSums) -> dict:
    return {
        "validation_mae": validation.mae, "validation_rmse": validation.rmse,
        "validation_mae_by_fold": validation.by_fold, "training_mae": training.mae,
    }


def prepare_wind(frame: pd.DataFrame, columns: list[str], dtype) -> pd.DataFrame:
    inputs = frame[columns].copy()
    inputs[WIND_DIRECTION] = inputs[WIND_DIRECTION].astype(dtype)
    return inputs


def staged_errors(
    model: HistGradientBoostingRegressor, inputs: pd.DataFrame, truth: np.ndarray, checkpoints: Iterable[int],
) -> dict[int, np.ndarray]:
    """Return the errors after each requested number of boosting iterations from one fitted model."""
    wanted = set(checkpoints)
    return {
        stage: prediction - truth
        for stage, prediction in enumerate(model.staged_predict(inputs), start=1) if stage in wanted
    }


def search_ridge(frame: pd.DataFrame, features: FeatureSummary, config: ProjectConfig) -> list[dict]:
    """Fit every penalty on the training rows of each block and score the validation rows."""
    folds = list(iter_chronological_folds(
        frame, validation_starts=config.validation_starts, test_start=config.test_start,
    ))
    alphas = sorted({*RIDGE_ALPHAS, config.ridge_alpha})
    sums = {(alpha, scope, part): ErrorSums() for alpha in alphas for scope in SCOPES for part in ("val", "train")}
    for fold in folds:
        training, validation = frame.loc[fold.train], frame.loc[fold.validation]
        for alpha, scope in product(alphas, SCOPES):
            predict = fit_ridge(training, features[f"{scope}_columns"], alpha=alpha)
            sums[alpha, scope, "val"].add_fold(predict(validation) - validation["target_pm25"].to_numpy())
            sums[alpha, scope, "train"].add_fold(predict(training) - training["target_pm25"].to_numpy())
    return [
        {"alpha": alpha, **{scope: summarize(sums[alpha, scope, "val"], sums[alpha, scope, "train"]) for scope in SCOPES}}
        for alpha in alphas
    ]


def search_boosting(frame: pd.DataFrame, features: FeatureSummary, config: ProjectConfig) -> list[dict]:
    """Fit each learning rate and leaf limit once per block and read every iteration count from it."""
    folds = list(iter_chronological_folds(
        frame, validation_starts=config.validation_starts, test_start=config.test_start,
    ))
    rates = sorted({*LEARNING_RATES, config.boosting.learning_rate})
    leaves = sorted({*LEAF_LIMITS, config.boosting.max_leaf_nodes})
    checkpoints = sorted({*ITERATION_CHECKPOINTS, config.boosting.max_iter})
    sums = {
        (rate, leaf, stage, scope, part): ErrorSums()
        for rate, leaf, stage, scope, part in product(rates, leaves, checkpoints, SCOPES, ("val", "train"))
    }
    for fold in folds:
        training, validation = frame.loc[fold.train], frame.loc[fold.validation]
        wind_dtype = training[WIND_DIRECTION].astype("category").dtype
        truth = {"val": validation["target_pm25"].to_numpy(), "train": training["target_pm25"].to_numpy()}
        prepared = {}
        for scope in SCOPES:
            columns, prepare = fit_inputs(training, features[f"{scope}_columns"])
            prepared[scope] = columns, {"val": prepare(validation), "train": prepare(training)}
        for scope, rate, leaf in product(SCOPES, rates, leaves):
            columns, parts = prepared[scope]
            inputs = {part: prepare_wind(values, columns, wind_dtype) for part, values in parts.items()}
            model = HistGradientBoostingRegressor(
                loss="squared_error", categorical_features="from_dtype", early_stopping=False,
                max_iter=max(checkpoints), learning_rate=rate, max_leaf_nodes=leaf,
                random_state=config.boosting.random_state,
            )
            model.fit(inputs["train"], training["target_pm25"])
            for part in ("val", "train"):
                for stage, errors in staged_errors(model, inputs[part], truth[part], checkpoints).items():
                    sums[rate, leaf, stage, scope, part].add_fold(errors)
    return [
        {
            "learning_rate": rate, "max_leaf_nodes": leaf, "max_iter": stage,
            **{scope: summarize(sums[rate, leaf, stage, scope, "val"], sums[rate, leaf, stage, scope, "train"])
               for scope in SCOPES},
        }
        for rate, leaf, stage in product(rates, leaves, checkpoints)
    ]


def check_reference(search: dict, ridge: RidgeSummary, boosting: BoostingSummary, config: ProjectConfig) -> None:
    """Confirm that the searched grid reproduces the saved validation results of the fixed settings."""
    reference = next(item for item in search["ridge"] if item["alpha"] == config.ridge_alpha)
    fixed = next(
        item for item in search["boosting"]
        if (item["learning_rate"], item["max_leaf_nodes"], item["max_iter"]) == (
            config.boosting.learning_rate, config.boosting.max_leaf_nodes, config.boosting.max_iter,
        )
    )
    for scope in SCOPES:
        if not isclose(reference[scope]["validation_mae"], ridge["overall"][scope]["mae"], abs_tol=1e-6):
            raise ValueError("The Ridge search does not reproduce the saved validation results.")
        if not isclose(fixed[scope]["validation_mae"], boosting["overall"][scope]["mae"], abs_tol=1e-6):
            raise ValueError("The boosting search does not reproduce the saved validation results.")


def search_settings(
    frame: pd.DataFrame, features: FeatureSummary, config: ProjectConfig,
    ridge: RidgeSummary, boosting: BoostingSummary,
) -> dict:
    if not frame["target_time"].lt(pd.Timestamp(config.test_start)).all():
        raise ValueError("The search must use development rows only.")
    result = {
        **validation_settings(config),
        "archive_sha256": features["archive_sha256"],
        "validation_rows": sum(fold["validation_rows"] for fold in ridge["folds"]),
        "selection_metric": config.primary_metric,
        "ridge": search_ridge(frame, features, config),
        "boosting": search_boosting(frame, features, config),
        "fixed_boosting": asdict(config.boosting),
    }
    check_reference(result, ridge, boosting, config)
    return result
