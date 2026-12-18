"""Chronological blocks and the input transformations fitted within each training block."""

import json
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TextIO, TypedDict

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from pm25.components import fit_inputs, input_variance_range
from pm25.data import STATION_ARCHIVE_SHA256
from pm25.features import METADATA_COLUMNS, FeatureSummary


WIND_DIRECTION = "wind_direction"
MISSING_WIND = "__missing__"


@dataclass(frozen=True, slots=True)
class ChronologicalFold:
    start: date
    end_exclusive: date
    first_forecast: pd.Timestamp
    train_before: pd.Timestamp
    train: pd.Series
    validation: pd.Series
    embargoed_targets: int


class TransformationAudit(TypedDict):
    features_out: int
    training_missing_before: int
    validation_missing_before: int
    training_nonfinite_after: int
    validation_nonfinite_after: int
    training_pm25_median: float
    wind_categories: list[str]
    unseen_wind_rows: int


class PreprocessingFoldAudit(TypedDict):
    start: str
    end_exclusive: str
    first_validation_forecast: str
    training_target_cutoff: str
    last_training_target: str
    training_rows: int
    validation_rows: int
    embargoed_targets: int
    local: TransformationAudit
    network: TransformationAudit
    component_variance: list[float]


class PreprocessingSummary(TypedDict):
    archive_sha256: str
    test_start: str
    horizon_hours: int
    validation_starts: list[str]
    pm25_lags: list[int]
    feature_rows: int
    folds: list[PreprocessingFoldAudit]


def load_development_features(path: Path, summary: FeatureSummary) -> pd.DataFrame:
    data_path = path.with_suffix(".csv.gz")
    try:
        frame = read_feature_table(data_path, summary)
    except FileNotFoundError as error:
        raise ValueError(f"Missing {data_path}. Rerun 'uv run --locked pm25 build-features'.") from error
    if not frame["target_time"].lt(pd.Timestamp(summary["test_start"])).all():
        raise ValueError("The development feature table contains a final-test timestamp. Rerun build-features.")
    return frame


def read_feature_table(source: Path | TextIO, summary: FeatureSummary) -> pd.DataFrame:
    """Read and validate the common development and final-test feature schema."""
    numeric = [column for column in summary["network_columns"] if column != WIND_DIRECTION]
    dtypes = dict.fromkeys(["target_pm25", *numeric], "float64")
    frame = pd.read_csv(
        source, keep_default_na=False, na_values=[""],
        dtype={**dtypes, "station": "string", WIND_DIRECTION: "object"},
        parse_dates=["forecast_time", "target_time"], date_format="%Y-%m-%dT%H:%M",
    )
    if list(frame.columns) != [*METADATA_COLUMNS, *summary["network_columns"]]:
        raise ValueError("The feature table does not match the columns in its summary. Rerun build-features.")
    if len(frame) != summary["rows"] or frame["target_pm25"].count() != summary["observed_targets"]:
        raise ValueError("The feature table does not match the row counts in its summary. Rerun build-features.")
    if (
        frame[["forecast_time", "target_time"]].isna().any().any()
        or not pd.api.types.is_datetime64_any_dtype(frame["forecast_time"])
        or not pd.api.types.is_datetime64_any_dtype(frame["target_time"])
        or not frame["target_time"].sub(frame["forecast_time"]).eq(pd.Timedelta(hours=summary["horizon_hours"])).all()
    ):
        raise ValueError("The feature table contains invalid timestamps or an incorrect horizon.")
    return frame


def iter_chronological_folds(
    frame: pd.DataFrame, *, validation_starts: tuple[date, ...], test_start: date
) -> Iterator[ChronologicalFold]:
    """Use only labels known before the first validation forecast is issued."""
    if not validation_starts or tuple(sorted(set(validation_starts))) != validation_starts:
        raise ValueError("Set evaluation.validation_starts to strictly increasing dates.")
    if validation_starts[-1] >= test_start:
        raise ValueError("Every validation block must start before the final test.")
    target_time = frame["target_time"]
    observed = frame["target_pm25"].notna()
    boundaries = (*validation_starts, test_start)
    for start, end in zip(boundaries[:-1], boundaries[1:], strict=True):
        start_time = pd.Timestamp(start)
        validation = observed & target_time.ge(start_time) & target_time.lt(pd.Timestamp(end))
        if not validation.any():
            raise ValueError(f"The validation block starting {start} has no observed targets.")
        first_forecast = frame.loc[validation, "forecast_time"].min()
        train_before = min(start_time, first_forecast)
        train = observed & target_time.lt(train_before)
        if not train.any():
            raise ValueError(f"No training labels are available before the first forecast of {start}.")
        embargoed = int((observed & target_time.ge(train_before) & target_time.lt(start_time)).sum())
        yield ChronologicalFold(start, end, first_forecast, train_before, train, validation, embargoed)


def make_preprocessor(columns: Sequence[str]) -> ColumnTransformer:
    """Return a fresh transformer that can be fitted within each training block."""
    numeric_columns = [column for column in columns if column != WIND_DIRECTION]
    numeric = Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("scale", StandardScaler()),
    ])
    categorical = Pipeline([
        ("impute", SimpleImputer(strategy="constant", fill_value=MISSING_WIND)),
        ("one_hot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer([
        ("numeric", numeric, numeric_columns),
        ("wind", categorical, [WIND_DIRECTION]),
    ])


def audit_transformer(
    training: pd.DataFrame, validation: pd.DataFrame, columns: list[str]
) -> TransformationAudit:
    columns, prepare = fit_inputs(training, columns)
    training, validation = prepare(training), prepare(validation)
    numeric_columns = [column for column in columns if column != WIND_DIRECTION]
    empty_numeric = [column for column in numeric_columns if training[column].isna().all()]
    if empty_numeric:
        raise ValueError(f"No training measurements to estimate the median of {', '.join(empty_numeric)}.")

    transformer = make_preprocessor(columns)
    training_values = transformer.fit_transform(training[columns])
    validation_values = transformer.transform(validation[columns])
    training_nonfinite = int(np.count_nonzero(~np.isfinite(training_values)))
    validation_nonfinite = int(np.count_nonzero(~np.isfinite(validation_values)))
    if training_nonfinite or validation_nonfinite:
        raise ValueError("Preprocessing produced non-finite inputs.")

    wind = transformer.named_transformers_["wind"].named_steps["one_hot"]
    categories = wind.categories_[0].tolist()
    imputer = transformer.named_transformers_["numeric"].named_steps["impute"]
    return {
        "features_out": training_values.shape[1],
        "training_missing_before": int(training[columns].isna().to_numpy().sum()),
        "validation_missing_before": int(validation[columns].isna().to_numpy().sum()),
        "training_nonfinite_after": training_nonfinite,
        "validation_nonfinite_after": validation_nonfinite,
        "training_pm25_median": float(imputer.statistics_[numeric_columns.index("pm25_lag_0h")]),
        "wind_categories": categories,
        "unseen_wind_rows": int((~validation[WIND_DIRECTION].fillna(MISSING_WIND).isin(categories)).sum()),
    }


def audit_preprocessing(
    frame: pd.DataFrame, features: FeatureSummary, *, validation_starts: tuple[date, ...], test_start: date
) -> PreprocessingSummary:
    folds: list[PreprocessingFoldAudit] = []
    for fold in iter_chronological_folds(frame, validation_starts=validation_starts, test_start=test_start):
        training = frame.loc[fold.train]
        validation = frame.loc[fold.validation]
        last_training_target = training["target_time"].max()
        folds.append({
            "start": fold.start.isoformat(),
            "end_exclusive": fold.end_exclusive.isoformat(),
            "first_validation_forecast": fold.first_forecast.isoformat(timespec="minutes"),
            "training_target_cutoff": fold.train_before.isoformat(timespec="minutes"),
            "last_training_target": last_training_target.isoformat(timespec="minutes"),
            "training_rows": len(training),
            "validation_rows": len(validation),
            "embargoed_targets": fold.embargoed_targets,
            "local": audit_transformer(training, validation, features["local_columns"]),
            "network": audit_transformer(training, validation, features["network_columns"]),
            "component_variance": input_variance_range(training, features["network_columns"]),
        })
    return {
        "archive_sha256": STATION_ARCHIVE_SHA256,
        "test_start": test_start.isoformat(),
        "horizon_hours": features["horizon_hours"],
        "validation_starts": [start.isoformat() for start in validation_starts],
        "pm25_lags": features["pm25_lags"],
        "feature_rows": len(frame),
        "folds": folds,
    }


def write_preprocessing(path: Path, summary: PreprocessingSummary) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temp_dir:
        staged = Path(temp_dir) / path.name
        staged.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        staged.replace(path)


def read_preprocessing(
    path: Path, *, horizon_hours: int, test_start: date,
    validation_starts: tuple[date, ...], pm25_lags: tuple[int, ...],
) -> PreprocessingSummary:
    try:
        summary = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path}. Run 'uv run --locked pm25 audit-preprocessing' first.") from error
    if (
        not isinstance(summary, dict)
        or summary.get("archive_sha256") != STATION_ARCHIVE_SHA256
        or summary.get("test_start") != test_start.isoformat()
        or summary.get("horizon_hours") != horizon_hours
        or summary.get("validation_starts") != [start.isoformat() for start in validation_starts]
        or summary.get("pm25_lags") != list(pm25_lags)
    ):
        raise ValueError(f"{path} does not match the preprocessing settings. Rerun 'uv run --locked pm25 audit-preprocessing'.")
    return summary
