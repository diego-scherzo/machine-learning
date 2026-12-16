"""Explore model settings and cross-station inputs on development folds only."""

from dataclasses import asdict, replace
from functools import partial
from math import isclose

import numpy as np
import pandas as pd

from pm25.boosting import BoostingSummary, evaluate_boosting, predict_boosting
from pm25.config import ProjectConfig
from pm25.features import FeatureSummary
from pm25.forest import ForestSummary, predict_forest
from pm25.preprocessing import iter_chronological_folds
from pm25.ridge import RidgeSummary, evaluate_ridge, predict_ridge
from pm25.validation import Predict, ValidationForecast, ValidationSummary, score_errors, score_validation


RIDGE_ALPHAS = (0.1, 1.0, 100.0, 1000.0)
BOOSTING_LEAVES = (15, 31, 63)


def fold_support(result: ValidationSummary) -> list:
    return [
        (fold["start"], fold["end_exclusive"], fold["training_rows"], fold["validation_rows"], fold["common_rows"])
        for fold in result["folds"]
    ]


def validation_settings(config: ProjectConfig) -> dict:
    return {
        "test_start": config.test_start.isoformat(),
        "validation_starts": [date.isoformat() for date in config.validation_starts],
        "horizon_hours": config.horizon_hours,
        "pm25_lags": list(config.pm25_lags),
        "ridge_alpha": config.ridge_alpha,
        "forest_parameters": asdict(config.forest),
        "boosting_parameters": asdict(config.boosting),
    }


def analyze_reference_predictions(
    frame: pd.DataFrame, features: FeatureSummary, config: ProjectConfig,
    predict: Predict, reference: ValidationSummary,
) -> tuple[ValidationSummary, dict]:
    """Reuse local forecasts for median-only and zero-bound development checks."""
    median_columns = [*features["local_columns"], "other_pm25_median"]
    median_forecasts: list[ValidationForecast] = []
    results = {"local": [], "network": []}
    losses = {"local": [], "network": []}
    for index, fold in enumerate(iter_chronological_folds(
        frame, validation_starts=config.validation_starts, test_start=config.test_start,
    )):
        training = frame.loc[fold.train]
        validation = frame.loc[fold.validation]
        truth = validation["target_pm25"].to_numpy()
        if (truth < 0).any():
            raise ValueError("The zero-bound experiment requires nonnegative observed targets.")
        local = predict(training, validation, features["local_columns"])
        network = predict(training, validation, features["network_columns"])
        median_forecasts.append(ValidationForecast(
            fold=fold, targets=truth, persistence=validation["pm25_lag_0h"].to_numpy(),
            local=local, network=predict(training, validation, median_columns),
        ))
        expected = reference["folds"][index]
        for scope, prediction in (("local", local), ("network", network)):
            clipped = np.maximum(0, prediction)
            raw_errors = prediction - truth
            bounded_errors = clipped - truth
            raw = score_errors(raw_errors)
            bounded = score_errors(bounded_errors)
            if (
                expected["start"] != fold.start.isoformat()
                or expected["validation_rows"] != len(validation)
                or any(not isclose(raw[key], expected[scope][key], abs_tol=1e-8) for key in raw)
            ):
                raise ValueError("The zero-bound experiment does not reproduce the saved validation results.")
            losses[scope].append((raw_errors, bounded_errors))
            results[scope].append({
                "start": fold.start.isoformat(), "n": len(truth), "changed": int((prediction < 0).sum()),
                "negative_after": int((clipped < 0).sum()), "before": raw, "after": bounded,
            })
    bounds = {
        scope: {
            "n": sum(row["n"] for row in rows), "changed": sum(row["changed"] for row in rows),
            "negative_after": sum(row["negative_after"] for row in rows),
            "before": score_errors(np.concatenate([raw for raw, _ in losses[scope]])),
            "after": score_errors(np.concatenate([bounded for _, bounded in losses[scope]])),
            "folds": rows,
        }
        for scope, rows in results.items()
    }
    summary = score_validation(
        median_forecasts, features, feature_rows=len(frame),
        validation_starts=config.validation_starts, test_start=config.test_start,
    )
    return summary, bounds


def analyze_validation(
    frame: pd.DataFrame, features: FeatureSummary, config: ProjectConfig,
    ridge: RidgeSummary, forest: ForestSummary, boosting: BoostingSummary,
) -> dict:
    settings = {"validation_starts": config.validation_starts, "test_start": config.test_start}
    support = fold_support(ridge)
    if support != fold_support(forest) or support != fold_support(boosting) or not frame["target_time"].lt(pd.Timestamp(config.test_start)).all():
        raise ValueError("Exploratory comparisons require matched development-only validation blocks.")

    ridge_runs = {}
    for alpha in sorted({*RIDGE_ALPHAS, config.ridge_alpha}):
        if alpha == config.ridge_alpha:
            result = ridge
        else:
            result = evaluate_ridge(frame, features, alpha=alpha, **settings)
        if fold_support(result) != support:
            raise ValueError(f"Ridge alpha {alpha:g} changed the validation support.")
        ridge_runs[str(alpha)] = result

    boosting_runs = {}
    for leaves in sorted({*BOOSTING_LEAVES, config.boosting.max_leaf_nodes}):
        if leaves == config.boosting.max_leaf_nodes:
            result = boosting
        else:
            result = evaluate_boosting(
                frame, features, config=replace(config.boosting, max_leaf_nodes=leaves), **settings,
            )
        if fold_support(result) != support:
            raise ValueError(f"Boosting with {leaves} leaves changed the validation support.")
        boosting_runs[str(leaves)] = result

    median_ridge, ridge_bounds = analyze_reference_predictions(
        frame, features, config, partial(predict_ridge, alpha=config.ridge_alpha), ridge,
    )
    median_forest, forest_bounds = analyze_reference_predictions(
        frame, features, config, partial(predict_forest, config=config.forest), forest,
    )
    median_boosting, boosting_bounds = analyze_reference_predictions(
        frame, features, config, partial(predict_boosting, config=config.boosting), boosting,
    )
    for full, median_only in ((ridge, median_ridge), (forest, median_forest), (boosting, median_boosting)):
        if fold_support(median_only) != support or not isclose(
            full["overall"]["local"]["mae"], median_only["overall"]["local"]["mae"], abs_tol=1e-8,
        ):
            raise ValueError("The median-only experiment does not match the saved local configuration.")
    return {
        **validation_settings(config),
        "archive_sha256": features["archive_sha256"],
        "feature_rows": len(frame),
        "validation_rows": sum(fold["validation_rows"] for fold in ridge["folds"]),
        "ridge": ridge_runs, "boosting": boosting_runs,
        "median_only": {
            "ridge": {**median_ridge, "alpha": config.ridge_alpha},
            "forest": {**median_forest, "parameters": asdict(config.forest)},
            "boosting": {**median_boosting, "parameters": asdict(config.boosting)},
        },
        "nonnegative_predictions": {
            **{f"ridge_{scope}": result for scope, result in ridge_bounds.items()},
            **{f"forest_{scope}": result for scope, result in forest_bounds.items()},
            **{f"boosting_{scope}": result for scope, result in boosting_bounds.items()},
        },
    }
