"""Estimate the probability that PM2.5 reaches the alert threshold with a logistic regression."""

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import Pipeline

from pm25.components import fit_inputs
from pm25.config import ProjectConfig
from pm25.data import STATION_ARCHIVE_SHA256
from pm25.features import FeatureSummary
from pm25.preprocessing import iter_chronological_folds, make_preprocessor
from pm25.validation import FittedPredict

FILE_NAME = "logistic_validation.json"
# Same event as the alert analysis: a measure at or above the 90th percentile of the training targets.
EVENT_QUANTILE = .9
# Strength of the L2 penalty, the same value used by Ridge.
ALPHA = 1.0
# Probability cuts compared on the validation blocks.
PROBABILITY_GRID = tuple(round(float(value), 2) for value in np.arange(.05, .96, .05))


def event_threshold(training: pd.DataFrame) -> float:
    return float(training["target_pm25"].quantile(EVENT_QUANTILE))


def fit_logistic(training: pd.DataFrame, columns: list[str]) -> FittedPredict:
    """Return the probability of an event, fitted on the same scaled inputs used by Ridge."""
    inputs, prepare = fit_inputs(training, columns)
    model = Pipeline([
        ("preprocess", make_preprocessor(inputs)),
        ("logistic", LogisticRegression(alpha=ALPHA, max_iter=1000)),
    ])
    model.fit(prepare(training), training["target_pm25"] >= event_threshold(training))

    def predict(frame: pd.DataFrame) -> np.ndarray:
        return model.predict_proba(prepare(frame))[:, 1]

    return predict


def cut_scores(event: np.ndarray, probability: np.ndarray, cut: float) -> dict:
    alert = probability >= cut
    hits = int((alert & event).sum())
    recall = hits / int(event.sum())
    precision = hits / int(alert.sum()) if alert.any() else 0.0
    f1 = 2 * precision * recall / (precision + recall) if hits else 0.0
    return {"cut": cut, "recall": recall, "precision": precision, "f1": f1}


def evaluate_logistic(
    frame: pd.DataFrame, features: FeatureSummary, *, validation_starts: tuple[date, ...], test_start: date,
) -> dict:
    """Pool the validation probabilities and score how well they rank the events."""
    events: list[np.ndarray] = []
    probabilities = {"local": [], "network": []}
    folds = []
    for fold in iter_chronological_folds(frame, validation_starts=validation_starts, test_start=test_start):
        training, validation = frame.loc[fold.train], frame.loc[fold.validation]
        threshold = event_threshold(training)
        event = (validation["target_pm25"] >= threshold).to_numpy()
        events.append(event)
        for scope, pooled in probabilities.items():
            pooled.append(fit_logistic(training, features[f"{scope}_columns"])(validation))
        folds.append({
            "start": fold.start.isoformat(), "threshold": threshold,
            "validation_rows": len(validation), "events": int(event.sum()),
        })
    event = np.concatenate(events)
    scopes = {}
    for scope, pooled in probabilities.items():
        probability = np.concatenate(pooled)
        scopes[scope] = {
            "roc_auc": float(roc_auc_score(event, probability)),
            "average_precision": float(average_precision_score(event, probability)),
            "at_half": cut_scores(event, probability, .5),
        }
    return {
        "archive_sha256": STATION_ARCHIVE_SHA256,
        "test_start": test_start.isoformat(),
        "horizon_hours": features["horizon_hours"],
        "validation_starts": [start.isoformat() for start in validation_starts],
        "pm25_lags": features["pm25_lags"],
        "parameters": {"alpha": ALPHA, "event_quantile": EVENT_QUANTILE},
        "rows": int(event.size), "events": int(event.sum()), "folds": folds, "scopes": scopes,
    }


def read_logistic(config: ProjectConfig) -> dict:
    path: Path = config.analysis_dir / FILE_NAME
    rerun = "Run 'uv run --locked pm25 evaluate-logistic'."
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path}. {rerun}") from error
    expected = {
        "archive_sha256": STATION_ARCHIVE_SHA256,
        "test_start": config.test_start.isoformat(),
        "horizon_hours": config.horizon_hours,
        "validation_starts": [start.isoformat() for start in config.validation_starts],
        "pm25_lags": list(config.pm25_lags),
        "parameters": {"alpha": ALPHA, "event_quantile": EVENT_QUANTILE},
    }
    if any(result.get(name) != value for name, value in expected.items()):
        raise ValueError(f"{path} does not match the validation settings. {rerun}")
    return result


def logistic_lines(result: dict) -> list[str]:
    """Show how well the probabilities rank events, and the recall and precision at a cut of one half."""
    lines = [
        f"Logistic regression, event = PM2.5 >= training P90, {result['rows']} validation rows, "
        f"{result['events']} events",
        f"{'':<10}{'ROC AUC':>8}{'Avg prec.':>10}{'Cut':>6}{'Recall':>8}{'Precis.':>8}{'F1':>7}",
    ]
    for scope, scores in result["scopes"].items():
        item = scores["at_half"]
        lines.append(
            f"{scope.capitalize():<10}{scores['roc_auc']:>8.3f}{scores['average_precision']:>10.3f}"
            f"{item['cut']:>6.2f}{item['recall']:>8.1%}{item['precision']:>8.1%}{item['f1']:>7.3f}"
        )
    return lines
