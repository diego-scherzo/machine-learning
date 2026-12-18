"""Diagnose the residuals of the frozen final-test forecasts."""

import gzip
import json
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

from pm25.analysis import checksum
from pm25.holdout import HoldoutSummary, holdout_digest


MODELS = ("ridge_network", "forest_network", "boosting_network", "knn_network")
QUANTILE_LEVELS = tuple(np.round(np.concatenate((
    [0.0005, 0.001, 0.0025, 0.005, 0.01], np.linspace(0.02, 0.98, 49), [0.99, 0.995, 0.9975, 0.999, 0.9995],
)), 5))
DENSITY_BINS = 60
ACF_MAX_LAG = 48


def describe_residuals(residuals: np.ndarray) -> dict:
    centered = residuals - residuals.mean()
    sd = float(residuals.std(ddof=1))
    q1, median, q3 = np.quantile(residuals, [.25, .5, .75])
    return {
        "n": len(residuals), "mean": float(residuals.mean()), "median": float(median), "sd": sd,
        "q1": float(q1), "q3": float(q3),
        "skewness": float(np.mean(centered ** 3) / np.std(residuals) ** 3),
        "excess_kurtosis": float(np.mean(centered ** 4) / np.std(residuals) ** 4 - 3),
    }


def quantile_plot(residuals: np.ndarray) -> dict:
    """Pair the empirical residual quantiles with the quantiles of a normal with the same mean and scale."""
    normal = NormalDist(float(residuals.mean()), float(residuals.std(ddof=1)))
    return {
        "levels": [float(level) for level in QUANTILE_LEVELS],
        "empirical": [float(value) for value in np.quantile(residuals, QUANTILE_LEVELS)],
        "normal": [normal.inv_cdf(float(level)) for level in QUANTILE_LEVELS],
    }


def density(predicted: np.ndarray, residuals: np.ndarray, x_edges: np.ndarray, y_edges: np.ndarray) -> dict:
    counts, _, _ = np.histogram2d(predicted, residuals, bins=(x_edges, y_edges))
    return {"counts": counts.astype(int).tolist()}


def residual_by_prediction(predicted: np.ndarray, residuals: np.ndarray) -> list[dict]:
    """Summarize the spread of the residuals within quintiles of the predicted concentration."""
    edges = np.quantile(predicted, np.linspace(0, 1, 6))
    index = np.clip(np.searchsorted(edges, predicted, side="right") - 1, 0, 4)
    return [
        {
            "predicted_from": float(edges[i]), "predicted_to": float(edges[i + 1]), "n": int((index == i).sum()),
            "mean": float(residuals[index == i].mean()), "sd": float(residuals[index == i].std(ddof=1)),
        }
        for i in range(5)
    ]


def residual_autocorrelation(scored: pd.DataFrame, model: str) -> dict:
    """Correlate each station's residuals with its own residuals a fixed number of hours earlier."""
    wide = scored.assign(residual=scored[model] - scored["target_pm25"]).pivot(
        index="target_time", columns="station", values="residual",
    )
    wide.index = pd.to_datetime(wide.index)
    wide = wide.sort_index()
    wide = wide.reindex(pd.date_range(wide.index.min(), wide.index.max(), freq="h"))
    by_station = {
        station: [float(wide[station].autocorr(lag)) for lag in range(ACF_MAX_LAG + 1)]
        for station in wide.columns
    }
    return {"by_station": by_station, "mean": np.mean(list(by_station.values()), axis=0).tolist()}


def diagnose_residuals(predictions_path: Path, holdout: HoldoutSummary) -> dict:
    with gzip.open(predictions_path, "rt", encoding="utf-8", newline="") as stream:
        table = pd.read_csv(stream)
    observed = table["target_pm25"].notna()
    if int(observed.sum()) != holdout["observed_targets"]:
        raise ValueError("The saved predictions disagree with the final-test summary. Rerun diagnose-test.")
    truth = table.loc[observed, "target_pm25"].to_numpy()
    predictions = {model: table.loc[observed, model].to_numpy() for model in MODELS}
    residuals = {model: predictions[model] - truth for model in MODELS}
    x_edges = np.linspace(min(p.min() for p in predictions.values()), max(p.max() for p in predictions.values()), DENSITY_BINS + 1)
    low = min(np.quantile(r, .0005) for r in residuals.values())
    high = max(np.quantile(r, .9995) for r in residuals.values())
    y_edges = np.linspace(low, high, DENSITY_BINS + 1)
    return {
        "holdout_sha256": holdout_digest(holdout), "predictions_sha256": checksum(predictions_path),
        "convention": "prediction minus observation",
        "x_edges": x_edges.tolist(), "y_edges": y_edges.tolist(),
        "models": {
            model: {
                "summary": describe_residuals(residuals[model]),
                "quantiles": quantile_plot(residuals[model]),
                "density": density(predictions[model], residuals[model], x_edges, y_edges),
                "by_predicted_quintile": residual_by_prediction(predictions[model], residuals[model]),
                "autocorrelation": residual_autocorrelation(table.loc[observed], model),
            }
            for model in MODELS
        },
    }


def read_residuals(path: Path, holdout: HoldoutSummary, predictions_path: Path) -> dict:
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path}. Run 'uv run --locked pm25 diagnose-residuals'.") from error
    if (
        result.get("holdout_sha256") != holdout_digest(holdout)
        or result.get("predictions_sha256") != checksum(predictions_path)
    ):
        raise ValueError(f"{path} does not match the final-test results. Rerun diagnose-residuals.")
    if any("autocorrelation" not in details for details in result["models"].values()):
        raise ValueError("Missing the residual autocorrelation. Run 'uv run --locked pm25 diagnose-residuals'.")
    return result
