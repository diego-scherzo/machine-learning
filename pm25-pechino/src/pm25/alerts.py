"""Evaluate simulated alerts on saved test forecasts, with the levels chosen on validation."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from pm25.alert_levels import (
    CLASSIFIERS, LEVEL_GRID, REGRESSION_METHODS, THRESHOLD_GRID, read_alert_levels,
)
from pm25.analysis import OBSERVED_COLUMN, checksum
from pm25.config import ProjectConfig
from pm25.holdout import HoldoutSummary, holdout_digest
from pm25.uncertainty import block_totals, bootstrap_settings
from pm25.validation import MODEL_FAMILIES

FILE_NAME = "alert_diagnosis.json"
NETWORK_METHODS = ("persistence", *(f"{family}_network" for family in MODEL_FAMILIES))
CURVE_METHODS = (*NETWORK_METHODS, "logistic_network")
CURVE_PROBABILITIES = tuple(round(float(value), 2) for value in np.arange(.02, .99, .02))
PRINTED_THRESHOLDS = (50, 100, 150, 200, 250, 300)
LABELS = {
    "persistence": "Persistence",
    "ridge_local": "Ridge local", "ridge_network": "Ridge network",
    "forest_local": "Forest local", "forest_network": "Forest network",
    "boosting_local": "Boosting local", "boosting_network": "Boosting network",
    "knn_local": "k-NN local", "knn_network": "k-NN network",
    "logistic_local": "Logistic local", "logistic_network": "Logistic network",
}


def safe_ratio(numerator: float, denominator: float) -> float | None:
    return float(numerator / denominator) if denominator else None


def alert_counts(event: pd.Series, alert: pd.Series) -> dict:
    hits, missed = int((alert & event).sum()), int((~alert & event).sum())
    false_alarms, quiet = int((alert & ~event).sum()), int((~alert & ~event).sum())
    return {
        "hits": hits, "missed": missed, "false_alarms": false_alarms, "correct_quiet": quiet,
        "recall": safe_ratio(hits, hits + missed),
        "precision": safe_ratio(hits, hits + false_alarms),
        "false_alarm_rate": safe_ratio(false_alarms, false_alarms + quiet),
    }


def comparisons() -> dict[str, tuple[str, str, str]]:
    """Name each paired difference as (metric, method, reference): the method minus the reference."""
    pairs = {}
    for metric in ("recall", "precision"):
        for family in (*MODEL_FAMILIES, "logistic"):
            pairs[f"{metric}:{family}_network-persistence"] = (metric, f"{family}_network", "persistence")
            pairs[f"{metric}:{family}_network-{family}_local"] = (metric, f"{family}_network", f"{family}_local")
        pairs[f"{metric}:logistic_network-boosting_network"] = (metric, "logistic_network", "boosting_network")
    return pairs


def block_intervals(cases: pd.DataFrame, event: pd.Series, alerts: dict, holdout: HoldoutSummary,
                    config: ProjectConfig) -> dict:
    """Resample consecutive days, keeping each case's alerts together, and bound each paired difference."""
    dates = pd.date_range(
        pd.Timestamp(holdout["first_target"]).normalize(), pd.Timestamp(holdout["last_target"]).normalize(), freq="D",
    )
    columns = {"events": event.astype(int)}
    for method, alert in alerts.items():
        columns[f"{method}:hits"] = (alert & event).astype(int)
        columns[f"{method}:alerts"] = alert.astype(int)
    daily = pd.DataFrame(columns).groupby(cases["target_time"].dt.normalize()).sum().reindex(dates, fill_value=0)
    names = list(daily.columns)
    settings = config.bootstrap
    rng = np.random.default_rng(settings.random_state)
    totals = block_totals(daily.to_numpy(float), settings.block_days, settings.replicates, rng)
    pooled = daily.to_numpy(float).sum(axis=0)

    def metric(values: np.ndarray, kind: str, method: str) -> np.ndarray:
        numerator = values[..., names.index(f"{method}:hits")]
        denominator = values[..., names.index("events" if kind == "recall" else f"{method}:alerts")]
        if (denominator <= 0).any():
            raise ValueError("A resampled test period has no events or no alerts.")
        return numerator / denominator

    tail = (1 - settings.confidence_level) / 2
    result = {}
    for name, (kind, method, reference) in comparisons().items():
        difference = metric(totals, kind, method) - metric(totals, kind, reference)
        lower, upper = np.quantile(difference, (tail, 1 - tail))
        estimate = float(metric(pooled, kind, method) - metric(pooled, kind, reference))
        result[name] = {"estimate": estimate, "lower": float(lower), "upper": float(upper)}
    return result


def analyze_alerts(
    predictions_path: Path, diagnostics: dict, holdout: HoldoutSummary, config: ProjectConfig,
) -> dict:
    """Treat a measure at or above the training P90 as an event; each method alerts at its own validated level."""
    if diagnostics["holdout_sha256"] != holdout_digest(holdout):
        raise ValueError("The saved diagnostics do not match the final-test results. Rerun diagnose-test.")
    predictions_sha256 = checksum(predictions_path)
    if diagnostics["predictions_sha256"] != predictions_sha256:
        raise ValueError("The saved forecasts do not match the saved diagnostics. Rerun diagnose-test.")
    table = pd.read_csv(predictions_path, parse_dates=["target_time"])
    cases = table.dropna(subset=[OBSERVED_COLUMN, "persistence"]).reset_index(drop=True)
    if len(cases) != holdout["common_rows"]:
        raise ValueError("The cases with every forecast do not match the saved holdout evaluation.")
    threshold = float(diagnostics["thresholds"]["p90"])
    event = cases[OBSERVED_COLUMN] >= threshold
    # The persistence forecast is the PM2.5 measured at the issue hour, so it shows what was already known.
    ongoing = event & (cases["persistence"] >= threshold)
    validated = read_alert_levels(config)
    levels = {method: item["level"] for method, item in validated["methods"].items()}
    alerts = {method: cases[method] >= level for method, level in levels.items()}
    methods = {}
    for method, alert in alerts.items():
        methods[method] = {
            **alert_counts(event, alert),
            # Both measures use only the order of the scores, so they compare forecasts and probabilities.
            "roc_auc": float(roc_auc_score(event, cases[method])),
            "average_precision": float(average_precision_score(event, cases[method])),
            "ongoing": {"events": int(ongoing.sum()), "hits": int((alert & ongoing).sum())},
            "new": {"events": int((event & ~ongoing).sum()), "hits": int((alert & event & ~ongoing).sum())},
        }
    # For every other event threshold the levels were chosen on validation for that threshold.
    sweep = {
        method: [
            {"threshold": value, "level": level, **{key: score for key, score in alert_counts(
                cases[OBSERVED_COLUMN] >= value, cases[method] >= level).items() if key in ("recall", "precision")}}
            for value, level in zip(THRESHOLD_GRID, validated["levels_by_threshold"][method], strict=True)
        ]
        for method in REGRESSION_METHODS
    }
    curves = {}
    for method in CURVE_METHODS:
        grid = CURVE_PROBABILITIES if method in CLASSIFIERS else LEVEL_GRID
        points = []
        for level in grid:
            scores = alert_counts(event, cases[method] >= level)
            points.append({"cut": level, "recall": scores["recall"], "precision": scores["precision"]})
        curves[method] = points
    return {
        "holdout_sha256": holdout_digest(holdout), "predictions_sha256": predictions_sha256,
        "levels": levels, "curves": curves,
        "bootstrap": bootstrap_settings(config.bootstrap),
        "threshold": threshold, "p99": float(diagnostics["thresholds"]["p99"]),
        "training_rows": int(diagnostics["thresholds"]["training_rows"]),
        "cases": len(cases), "events": int(event.sum()), "methods": methods, "sweep": sweep,
        "intervals": block_intervals(cases, event, alerts, holdout, config),
    }


def read_alerts(config: ProjectConfig, holdout: HoldoutSummary) -> dict:
    path = config.analysis_dir / FILE_NAME
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path}. Run 'uv run --locked pm25 diagnose-alerts'.") from error
    predictions = config.analysis_dir / "holdout_predictions.csv.gz"
    levels = {method: item["level"] for method, item in read_alert_levels(config)["methods"].items()}
    if result.get("levels") != levels or (
        result.get("holdout_sha256") != holdout_digest(holdout)
        or result.get("predictions_sha256") != checksum(predictions)
        or result.get("bootstrap") != bootstrap_settings(config.bootstrap)
    ):
        raise ValueError(f"{path} does not match the final-test results. Rerun diagnose-alerts.")
    return result


def percent(value: float | None) -> str:
    return "n/a" if value is None else f"{100 * value:.1f}%"


def alert_lines(result: dict) -> list[str]:
    """Show hits, misses and false alarms, and how many already-high and new events each method catches."""
    lines = [
        f"Test events at or above the training P90 = {result['threshold']:.1f} ug/m3, {result['cases']} cases, "
        f"{result['events']} events",
        f"{'':<18}{'Level':>6}{'Hits':>6}{'Missed':>7}{'False':>6}{'Recall':>7}{'Prec.':>7}{'AUC':>7}{'AP':>7}",
    ]
    for method, scores in result["methods"].items():
        level = result["levels"][method]
        shown = f"{level:.2f}" if method in CLASSIFIERS else f"{level}"
        lines.append(
            f"{LABELS[method]:<18}{shown:>6}{scores['hits']:>6}{scores['missed']:>7}{scores['false_alarms']:>6}"
            f"{percent(scores['recall']):>7}{percent(scores['precision']):>7}"
            f"{scores['roc_auc']:>7.3f}{scores['average_precision']:>7.3f}"
        )
    lines.append("Each method alerts at its validation level: ug/m3, or probability for the logistic regression.")
    reference = result["methods"]["persistence"]
    lines += [
        "",
        f"Events already high at the issue hour: {reference['ongoing']['events']}; "
        f"events that start from below the threshold: {reference['new']['events']}",
        f"{'':<18}{'Already high':>14}{'New':>9}",
    ]
    for method, scores in result["methods"].items():
        ongoing, new = scores["ongoing"], scores["new"]
        lines.append(
            f"{LABELS[method]:<18}{percent(safe_ratio(ongoing['hits'], ongoing['events'])):>14}"
            f"{percent(safe_ratio(new['hits'], new['events'])):>9}"
        )
    return lines


def sweep_lines(result: dict) -> list[str]:
    """Show recall/precision at several event thresholds and the paired changes with their intervals."""
    short = ("Persist.", "Ridge", "Forest", "Boosting", "k-NN")
    lines = [
        "Recall/precision (%) by event threshold, levels chosen on validation, models with the other stations",
        f"{'Event':<11}" + "".join(f"{name:>12}" for name in short),
    ]
    for level in PRINTED_THRESHOLDS:
        cells = []
        for method in NETWORK_METHODS:
            point = next(item for item in result["sweep"][method] if item["threshold"] == level)
            cells.append("n/a" if point["recall"] is None or point["precision"] is None
                         else f"{100 * point['recall']:.0f}/{100 * point['precision']:.0f}")
        lines.append(f"{level:<11}" + "".join(f"{cell:>12}" for cell in cells))
    settings = result["bootstrap"]
    lines += [
        "",
        f"Paired changes in points, {settings['replicates']} resamples of {settings['block_days']}-day blocks, "
        f"{100 * settings['confidence_level']:.0f}% interval",
        f"{'':<32}{'Recall':>20}{'Precision':>20}",
    ]
    rows = [
        (family, reference, label)
        for family in (*MODEL_FAMILIES, "logistic")
        for reference, label in (("persistence", "vs persistence"), (f"{family}_local", "vs local"))
    ] + [("logistic", "boosting_network", "vs boosting")]
    for family, reference, label in rows:
        cells = []
        for kind in ("recall", "precision"):
            item = result["intervals"][f"{kind}:{family}_network-{reference}"]
            cells.append(f"{100 * item['estimate']:+.1f} [{100 * item['lower']:+.1f}, {100 * item['upper']:+.1f}]")
        name = LABELS[f"{family}_network"]
        lines.append(f"{name + ' ' + label:<32}" + "".join(f"{cell:>20}" for cell in cells))
    return lines
