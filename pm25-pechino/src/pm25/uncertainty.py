"""Estimate paired forecast uncertainty by resampling consecutive test days."""

import json
from dataclasses import asdict
from typing import TypedDict

import numpy as np
import pandas as pd

from pm25.config import BootstrapConfig, ProjectConfig
from pm25.holdout import HoldoutEvaluation, HoldoutSummary, holdout_digest


MODEL_NAMES = ("ridge", "forest", "boosting", "knn")


class Interval(TypedDict):
    lower: float
    upper: float


class BlockIntervals(TypedDict):
    block_days: int
    ridge: Interval
    forest: Interval
    boosting: Interval
    knn: Interval


class UncertaintySummary(TypedDict):
    holdout_sha256: str
    bootstrap: dict[str, object]
    observed_targets: int
    calendar_days: int
    min_daily_cases: int
    max_daily_cases: int
    lag_one_correlations: dict[str, float | None]
    mae_changes: dict[str, float]
    intervals: list[BlockIntervals]


def bootstrap_settings(config: BootstrapConfig) -> dict[str, object]:
    return {**asdict(config), "sensitivity_days": list(config.sensitivity_days)}


def block_totals(
    daily_totals: np.ndarray, block_days: int, replicates: int, rng: np.random.Generator,
) -> np.ndarray:
    """Draw overlapping day blocks and add up each column of the daily totals for every replicate."""
    days = len(daily_totals)
    if not 1 <= block_days < days:
        raise ValueError(f"Use block lengths from 1 to {days - 1} days for this test.")
    full_blocks, remainder = divmod(days, block_days)
    starts = rng.integers(0, days - block_days + 1, size=(replicates, full_blocks + bool(remainder)))
    stops = starts + block_days
    if remainder:
        stops[:, -1] = starts[:, -1] + remainder
    # Prefix sums give each sampled block's count and loss sums without copying cases.
    prefix = np.vstack((np.zeros(daily_totals.shape[1]), daily_totals.cumsum(axis=0)))
    return (prefix[stops] - prefix[starts]).sum(axis=1)


def block_samples(
    daily_totals: np.ndarray, block_days: int, replicates: int, rng: np.random.Generator,
) -> np.ndarray:
    """Draw overlapping day blocks and compute case-weighted differences."""
    totals = block_totals(daily_totals, block_days, replicates, rng)
    if (totals[:, 0] <= 0).any():
        raise ValueError("A resampled test period contains no observed targets.")
    return totals[:, 1:] / totals[:, :1]


def estimate_uncertainty(
    evaluation: HoldoutEvaluation, holdout: HoldoutSummary, config: BootstrapConfig,
) -> UncertaintySummary:
    """Use matched absolute-loss differences while keeping the fitted models fixed."""
    paired = evaluation.paired_errors
    span = ("first_target", "last_target", "training_rows", "observed_targets")
    if (
        any(evaluation.summary[key] != holdout[key] for key in span)
        or len(paired) != holdout["observed_targets"]
        or paired.duplicated(["station", "target_time"]).any()
        or not np.isfinite(paired[list(MODEL_NAMES)].to_numpy()).all()
    ):
        raise ValueError("The paired losses do not match the saved final test. Rerun evaluate-test.")

    dates = pd.date_range(
        pd.Timestamp(holdout["first_target"]).normalize(), pd.Timestamp(holdout["last_target"]).normalize(),
        freq="D",
    )
    grouped = paired.groupby(paired["target_time"].dt.normalize())
    counts = grouped.size().reindex(dates, fill_value=0)
    sums = grouped[list(MODEL_NAMES)].sum().reindex(dates, fill_value=0)
    pooled_changes = sums.sum() / counts.sum()
    reported_changes = [holdout[name]["overall"]["mae_change"] for name in MODEL_NAMES]
    if counts.sum() != len(paired) or not np.allclose(pooled_changes, reported_changes, rtol=0, atol=1e-8):
        raise ValueError("The paired MAE changes disagree with the saved final test. Rerun evaluate-test.")

    daily_means = sums.div(counts.where(counts > 0), axis="index")
    correlations: dict[str, float | None] = {}
    for model in MODEL_NAMES:
        lag_pairs = pd.concat([daily_means[model], daily_means[model].shift()], axis=1).dropna()
        correlations[model] = (
            float(lag_pairs.iloc[:, 0].corr(lag_pairs.iloc[:, 1]))
            if len(lag_pairs) >= 2 and lag_pairs.nunique().gt(1).all()
            else None
        )

    rng = np.random.default_rng(config.random_state)
    tail = (1 - config.confidence_level) / 2
    daily_totals = np.column_stack((counts, sums))
    intervals: list[BlockIntervals] = []
    for block_days in sorted((config.block_days, *config.sensitivity_days)):
        samples = block_samples(daily_totals, block_days, config.replicates, rng)
        lower, upper = np.quantile(samples, (tail, 1 - tail), axis=0)
        intervals.append({
            "block_days": block_days,
            **{name: {"lower": float(lower[i]), "upper": float(upper[i])} for i, name in enumerate(MODEL_NAMES)},
        })
    return {
        "holdout_sha256": holdout_digest(holdout),
        "bootstrap": bootstrap_settings(config),
        "observed_targets": len(paired),
        "calendar_days": len(dates),
        "min_daily_cases": int(counts.min()),
        "max_daily_cases": int(counts.max()),
        "lag_one_correlations": correlations,
        "mae_changes": {name: float(pooled_changes[name]) for name in MODEL_NAMES},
        "intervals": intervals,
    }


def read_uncertainty(config: ProjectConfig, holdout: HoldoutSummary) -> UncertaintySummary:
    path = config.uncertainty_summary
    rerun = "Run 'uv run --locked pm25 estimate-uncertainty'."
    try:
        summary = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path}. {rerun}") from error
    if (
        not isinstance(summary, dict)
        or summary.get("holdout_sha256") != holdout_digest(holdout)
        or summary.get("bootstrap") != bootstrap_settings(config.bootstrap)
    ):
        raise ValueError(f"{path} does not match the current final test or bootstrap settings. {rerun}")
    return summary
