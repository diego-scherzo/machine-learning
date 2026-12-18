"""Measure which inputs the fitted models rely on, by permuting them in the validation blocks."""

import json
from functools import partial

import numpy as np
import pandas as pd

from pm25.boosting import fit_boosting
from pm25.components import COMPONENT_COLUMNS, fit_inputs
from pm25.config import ProjectConfig
from pm25.data import STATION_ARCHIVE_SHA256
from pm25.features import FeatureSummary
from pm25.forest import fit_forest
from pm25.knn import fit_knn
from pm25.preprocessing import WIND_DIRECTION, iter_chronological_folds
from pm25.ridge import fit_ridge
from pm25.sensitivity import validation_settings
from pm25.validation import ValidationSummary

REPEATS = 5
SEED = 42
FILE_NAME = "permutation_importance.json"


def input_groups(columns: list[str]) -> dict[str, list[str]]:
    """Split the model inputs into the four families described in the feature step."""
    weather = {"temp", "pres", "dewp", "rain", "wspm", WIND_DIRECTION}
    groups = {
        "station": [name for name in columns if name.startswith("pm25_lag_")],
        "others": [name for name in columns if name in COMPONENT_COLUMNS],
        "weather": [name for name in columns if name in weather],
        "calendar": [name for name in columns if name.startswith(("hour_", "month_"))],
    }
    if sorted(sum(groups.values(), [])) != sorted(columns):
        raise ValueError("Every model input must belong to exactly one group.")
    return groups


def analyze_importance(
    frame: pd.DataFrame, features: FeatureSummary, config: ProjectConfig, references: dict[str, ValidationSummary],
) -> dict:
    """Fit the network configuration on each block and record how much the MAE grows when inputs are shuffled."""
    columns = [*features["local_columns"], *COMPONENT_COLUMNS]
    groups = input_groups(columns)
    targets_sets = {**{f"group:{name}": names for name, names in groups.items()},
                    **{f"column:{name}": [name] for name in columns}}
    fits = {
        "ridge": partial(fit_ridge, alpha=config.ridge_alpha),
        "forest": partial(fit_forest, config=config.forest),
        "boosting": partial(fit_boosting, config=config.boosting),
        "knn": partial(fit_knn, config=config.knn),
    }
    absolute = {model: {key: np.zeros(REPEATS) for key in targets_sets} for model in fits}
    baseline = dict.fromkeys(fits, 0.0)
    rows = 0
    generator = np.random.default_rng(SEED)
    for fold in iter_chronological_folds(frame, validation_starts=config.validation_starts, test_start=config.test_start):
        # The components are estimated once per block, and then shuffled like any other input.
        _, prepare = fit_inputs(frame.loc[fold.train], features["network_columns"])
        training = prepare(frame.loc[fold.train]).assign(target_pm25=frame.loc[fold.train, "target_pm25"])
        validation = prepare(frame.loc[fold.validation]).assign(
            target_pm25=frame.loc[fold.validation, "target_pm25"],
        ).reset_index(drop=True)
        truth = validation["target_pm25"].to_numpy()
        rows += len(truth)
        # The same shuffles serve every model and every set of inputs.
        orders = [generator.permutation(len(truth)) for _ in range(REPEATS)]
        for model, fit in fits.items():
            predict = fit(training, columns)
            baseline[model] += float(np.abs(predict(validation) - truth).sum())
            for key, names in targets_sets.items():
                for repeat, order in enumerate(orders):
                    shuffled = validation.copy()
                    for name in names:
                        shuffled[name] = validation[name].array.take(order)
                    absolute[model][key][repeat] += np.abs(predict(shuffled) - truth).sum()
    models = {}
    for model, sums in absolute.items():
        mae = baseline[model] / rows
        if not np.isclose(mae, references[model]["overall"]["network"]["mae"], rtol=0, atol=1e-8):
            raise ValueError(f"The refitted {model} model does not reproduce the saved validation MAE.")
        increases = {key: values / rows - mae for key, values in sums.items()}
        models[model] = {
            "mae": mae,
            "groups": {name: {"increase": float(increases[f"group:{name}"].mean()),
                              "sd": float(increases[f"group:{name}"].std())} for name in groups},
            "columns": {name: {"increase": float(increases[f"column:{name}"].mean()),
                               "sd": float(increases[f"column:{name}"].std())} for name in columns},
        }
    return {
        **validation_settings(config),
        "archive_sha256": features["archive_sha256"],
        "repeats": REPEATS, "seed": SEED, "validation_rows": rows, "groups": groups, "models": models,
    }


def read_importance(config: ProjectConfig) -> dict:
    path = config.analysis_dir / FILE_NAME
    rerun = "Run 'uv run --locked pm25 analyze-importance'."
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Missing {path}. {rerun}") from error
    expected = {**validation_settings(config), "archive_sha256": STATION_ARCHIVE_SHA256,
                "repeats": REPEATS, "seed": SEED}
    if any(result.get(name) != value for name, value in expected.items()):
        raise ValueError(f"{path} does not match the validation settings. {rerun}")
    return result


def importance_lines(result: dict) -> list[str]:
    """Show the MAE increase for each family of inputs and for the single inputs that matter most."""
    models = result["models"]
    header = f"{'':<22}{'Ridge':>9}{'Forest':>9}{'Boosting':>9}{'k-NN':>9}"
    lines = [
        f"MAE increase (ug/m3) after {result['repeats']} shuffles, {result['validation_rows']} validation rows",
        "Models with the other stations",
        header,
        f"{'MAE as fitted':<22}" + "".join(f"{models[m]['mae']:>9.2f}" for m in models),
        "Families of inputs",
    ]
    names = {"station": "station PM2.5 (lags)", "others": "other stations", "weather": "weather",
             "calendar": "calendar"}
    for key, label in names.items():
        lines.append(f"  {label:<20}" + "".join(f"{models[m]['groups'][key]['increase']:>+9.2f}" for m in models))
    lines.append("Single inputs, the six largest on average")
    columns = list(models["ridge"]["columns"])
    ranked = sorted(columns, key=lambda c: -sum(models[m]["columns"][c]["increase"] for m in models))
    for column in ranked[:6]:
        lines.append(f"  {column:<20}" + "".join(f"{models[m]['columns'][column]['increase']:>+9.2f}" for m in models))
    return lines
