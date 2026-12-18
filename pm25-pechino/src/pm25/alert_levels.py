"""Choose, on the validation blocks, the level at which each method raises an alert."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from pm25.boosting import fit_boosting
from pm25.config import ProjectConfig
from pm25.data import STATION_ARCHIVE_SHA256
from pm25.features import FeatureSummary
from pm25.forest import fit_forest
from pm25.knn import fit_knn
from pm25.logistic import PROBABILITY_GRID, cut_scores, event_threshold, fit_logistic
from pm25.preprocessing import iter_chronological_folds
from pm25.ridge import fit_ridge
from pm25.sensitivity import validation_settings
from pm25.validation import MODEL_FAMILIES

FILE_NAME = "alert_levels.json"
SCOPES = ("local", "network")
REGRESSION_METHODS = (
    "persistence", *(f"{family}_{scope}" for family in MODEL_FAMILIES for scope in SCOPES),
)
CLASSIFIERS = tuple(f"logistic_{scope}" for scope in SCOPES)
# Levels compared for concentration forecasts, in ug/m3. Probabilities use PROBABILITY_GRID.
LEVEL_GRID = tuple(range(20, 401, 5))
# Event thresholds, in ug/m3, explored besides the training P90.
THRESHOLD_GRID = tuple(range(50, 351, 10))


def best_level(event: np.ndarray, score: np.ndarray, grid: tuple) -> dict:
    """Return the level with the highest F1, the lowest one in case of a tie."""
    return max((cut_scores(event, score, level) for level in grid), key=lambda item: item["f1"])


def validation_scores(
    frame: pd.DataFrame, features: FeatureSummary, config: ProjectConfig,
) -> tuple[pd.DataFrame, list[dict]]:
    """Forecast every validation block with every method, keeping the cases that all of them cover."""
    fits = {
        "ridge": lambda training, columns: fit_ridge(training, columns, alpha=config.ridge_alpha),
        "forest": lambda training, columns: fit_forest(training, columns, config=config.forest),
        "boosting": lambda training, columns: fit_boosting(training, columns, config=config.boosting),
        "knn": lambda training, columns: fit_knn(training, columns, config=config.knn),
        "logistic": fit_logistic,
    }
    blocks, folds = [], []
    for fold in iter_chronological_folds(frame, validation_starts=config.validation_starts, test_start=config.test_start):
        training, validation = frame.loc[fold.train], frame.loc[fold.validation]
        common = validation[validation["pm25_lag_0h"].notna()]
        threshold = event_threshold(training)
        block = pd.DataFrame({
            "observed": common["target_pm25"].to_numpy(),
            "threshold": threshold,
            "persistence": common["pm25_lag_0h"].to_numpy(),
        })
        for family, fit in fits.items():
            for scope in SCOPES:
                block[f"{family}_{scope}"] = fit(training, features[f"{scope}_columns"])(common)
        blocks.append(block)
        folds.append({"start": fold.start.isoformat(), "threshold": threshold, "validation_rows": len(common)})
    return pd.concat(blocks, ignore_index=True), folds


def select_alert_levels(frame: pd.DataFrame, features: FeatureSummary, config: ProjectConfig) -> dict:
    """Apply one rule to every method: the level with the highest F1 on the pooled validation cases."""
    scores, folds = validation_scores(frame, features, config)
    observed = scores["observed"].to_numpy()
    threshold = scores["threshold"].to_numpy()
    event = observed >= threshold
    methods = {}
    for method in (*REGRESSION_METHODS, *CLASSIFIERS):
        score = scores[method].to_numpy()
        grid = PROBABILITY_GRID if method in CLASSIFIERS else LEVEL_GRID
        chosen = best_level(event, score, grid)
        methods[method] = {"level": chosen["cut"], **{key: chosen[key] for key in ("recall", "precision", "f1")}}
        if method not in CLASSIFIERS:
            # The naive rule, for comparison: alert when the forecast reaches the event threshold itself.
            naive = cut_scores(event, score - threshold, 0.0)
            methods[method]["at_event_level"] = {key: naive[key] for key in ("recall", "precision", "f1")}
    by_threshold = {
        method: [
            best_level(observed >= value, scores[method].to_numpy(), LEVEL_GRID)["cut"] for value in THRESHOLD_GRID
        ]
        for method in REGRESSION_METHODS
    }
    return {
        **validation_settings(config),
        "archive_sha256": features["archive_sha256"],
        "rows": int(len(scores)), "events": int(event.sum()), "folds": folds, "methods": methods,
        "thresholds": list(THRESHOLD_GRID), "levels_by_threshold": by_threshold,
    }


def read_alert_levels(config: ProjectConfig) -> dict:
    path: Path = config.analysis_dir / FILE_NAME
    rerun = "Run 'uv run --locked pm25 select-alert-levels'."
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path}. {rerun}") from error
    expected = {
        **validation_settings(config), "archive_sha256": STATION_ARCHIVE_SHA256,
        "thresholds": list(THRESHOLD_GRID),
    }
    if any(result.get(name) != value for name, value in expected.items()):
        raise ValueError(f"{path} does not match the validation settings. {rerun}")
    return result


def level_lines(result: dict, labels: dict[str, str]) -> list[str]:
    """Show, for each method, the naive rule next to the level chosen on validation."""
    lines = [
        f"Alert levels on validation, event = PM2.5 >= training P90, {result['rows']} cases, "
        f"{result['events']} events",
        f"{'':<18}{'Level = P90':>18}{'Chosen level':>30}",
        f"{'Method':<18}{'Recall':>9}{'Precis.':>9}{'Level':>9}{'Recall':>8}{'Precis.':>9}{'F1':>7}",
    ]
    for method, item in result["methods"].items():
        naive = item.get("at_event_level")
        left = f"{naive['recall']:>9.1%}{naive['precision']:>9.1%}" if naive else f"{'-':>9}{'-':>9}"
        level = f"{item['level']:.2f}" if method in CLASSIFIERS else f"{item['level']}"
        lines.append(
            f"{labels[method]:<18}{left}{level:>9}{item['recall']:>8.1%}{item['precision']:>9.1%}{item['f1']:>7.3f}"
        )
    lines.append("Levels in ug/m3, probabilities for the logistic regression. Each level has the highest F1.")
    return lines
