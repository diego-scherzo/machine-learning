"""Principal components of PM2.5 across stations: how the network moves together and what the models receive."""

import json
from collections.abc import Callable

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA

from pm25.config import ProjectConfig
from pm25.data import STATION_ARCHIVE_SHA256

FILE_NAME = "station_components.json"
SHOWN_COMPONENTS = 3
# Columns of the feature table with the simultaneous PM2.5 of each station.
STATION_PREFIX = "pm25_at_"
# The models receive the other stations through their first components: two already explain over 90%.
INPUT_COMPONENTS = 2
COMPONENT_COLUMNS = tuple(f"network_pc{number}" for number in range(1, INPUT_COMPONENTS + 1))

type Reduce = Callable[[pd.DataFrame], pd.DataFrame]


def orient(loadings: np.ndarray) -> np.ndarray:
    """The sign of a component is arbitrary: fix it so that the largest loading is positive."""
    largest = loadings[np.arange(len(loadings)), np.abs(loadings).argmax(axis=1)]
    return loadings * np.sign(largest)[:, None]


def fit_station_models(training: pd.DataFrame, station_columns: list[str]) -> dict:
    """For each station, fit the components of the other stations on its training rows.

    Missing readings take the training median of that station, then each station is standardised.
    """
    fitted = {}
    for station, rows in training.groupby("station"):
        others = [column for column in station_columns if column != f"{STATION_PREFIX}{station}"]
        median = rows[others].median()
        filled = rows[others].fillna(median)
        mean, scale = filled.mean(), filled.std(ddof=0).replace(0, 1)
        model = PCA(INPUT_COMPONENTS, svd_solver="full").fit(((filled - mean) / scale).to_numpy())
        fitted[station] = (others, median, mean, scale, model)
    return fitted


def input_variance_range(training: pd.DataFrame, columns: list[str]) -> list[float]:
    """Lowest and highest share of variance kept by the input components across the stations."""
    station_columns = [column for column in columns if column.startswith(STATION_PREFIX)]
    shares = [
        float(model.explained_variance_ratio_.sum())
        for *_, model in fit_station_models(training, station_columns).values()
    ]
    return [min(shares), max(shares)]


def fit_components(training: pd.DataFrame, station_columns: list[str]) -> Reduce:
    """Return the function that turns the station readings into the components of each target station."""
    fitted = fit_station_models(training, station_columns)

    def reduce(frame: pd.DataFrame) -> pd.DataFrame:
        scores = np.empty((len(frame), INPUT_COMPONENTS))
        for station in frame["station"].unique():
            others, median, mean, scale, model = fitted[station]
            own = frame["station"].eq(station).to_numpy()
            standardized = (frame.loc[own, others].fillna(median) - mean) / scale
            scores[own] = (standardized.to_numpy() - model.mean_) @ orient(model.components_).T
        return pd.DataFrame(scores, index=frame.index, columns=list(COMPONENT_COLUMNS))

    return reduce


def fit_inputs(training: pd.DataFrame, columns: list[str]) -> tuple[list[str], Reduce]:
    """Return the model inputs and the function that builds them, estimated on the training rows only.

    Station readings are replaced by their principal components; the other columns pass through.
    """
    station_columns = [column for column in columns if column.startswith(STATION_PREFIX)]
    if not station_columns:
        return columns, lambda frame: frame[columns]
    reduce = fit_components(training, station_columns)
    kept = [column for column in columns if column not in station_columns]

    def prepare(frame: pd.DataFrame) -> pd.DataFrame:
        return pd.concat([frame[kept], reduce(frame)], axis=1)

    return [*kept, *COMPONENT_COLUMNS], prepare


def analyze_components(frame: pd.DataFrame, config: ProjectConfig) -> dict:
    """Use the issue hours of the development table in which all stations have a PM2.5 measurement."""
    if not frame["target_time"].lt(pd.Timestamp(config.test_start)).all():
        raise ValueError("The component analysis must use development rows only.")
    wide = frame.pivot(index="forecast_time", columns="station", values="pm25_lag_0h")
    complete = wide.dropna()
    if len(complete) <= complete.shape[1]:
        raise ValueError("Too few hours with every station to estimate the components.")
    # Each station is standardised, so a station with higher levels does not dominate the first component.
    standardised = (complete - complete.mean()) / complete.std(ddof=0)
    model = PCA().fit(standardised.to_numpy())
    loadings = orient(model.components_)
    ratios = model.explained_variance_ratio_
    cumulative = np.cumsum(ratios)
    return {
        "archive_sha256": STATION_ARCHIVE_SHA256,
        "test_start": config.test_start.isoformat(),
        "hours": int(len(wide)), "complete_hours": int(len(complete)),
        "stations": [str(name) for name in wide.columns],
        "explained_ratio": [float(value) for value in ratios],
        "components_for_90": int(np.searchsorted(cumulative, .90) + 1),
        "components_for_95": int(np.searchsorted(cumulative, .95) + 1),
        "loadings": [[float(value) for value in row] for row in loadings[:SHOWN_COMPONENTS]],
    }


def read_components(config: ProjectConfig) -> dict:
    path = config.analysis_dir / FILE_NAME
    rerun = "Run 'uv run --locked pm25 analyze-components'."
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path}. {rerun}") from error
    if result.get("archive_sha256") != STATION_ARCHIVE_SHA256 or result.get("test_start") != config.test_start.isoformat():
        raise ValueError(f"{path} does not match the development period. {rerun}")
    return result


def component_lines(result: dict) -> list[str]:
    """Show the share of variance of each component and the station weights of the first three."""
    ratios = result["explained_ratio"]
    lines = [
        f"PCA of PM2.5 at {len(result['stations'])} stations, standardised per station",
        f"Hours with every station: {result['complete_hours']} of {result['hours']} development issue hours",
        f"{'Component':<11}{'Variance':>10}{'Cumulative':>12}",
    ]
    total = 0.0
    for index, ratio in enumerate(ratios[:6], start=1):
        total += ratio
        lines.append(f"PC{index:<9}{ratio:>10.1%}{total:>12.1%}")
    lines += [
        f"Components needed: {result['components_for_90']} for 90%, {result['components_for_95']} for 95%",
        "",
        f"{'Station weight':<17}{'PC1':>8}{'PC2':>8}{'PC3':>8}",
    ]
    for position, station in enumerate(result["stations"]):
        lines.append(f"{station:<17}" + "".join(f"{row[position]:>8.2f}" for row in result["loadings"]))
    return lines
