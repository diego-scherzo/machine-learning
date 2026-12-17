"""Prepare report tables, code excerpts and figures from the saved analyses."""

from base64 import b64encode
from datetime import date, datetime
from html import escape
from inspect import getsource
from struct import unpack_from
from textwrap import dedent

from pm25.analysis import MODEL_COLUMNS, checksum, read_analysis
from pm25.analysis_figures import (
    BAND_LABELS, FEATURE_LABELS, VARIABLE_NAMES, group_mae_change, render_report_figures,
)
from pm25.boosting import fit_boosting
from pm25.config import ProjectConfig
from pm25.data import STATION_ARCHIVE_SHA256
from pm25.exploration import ExplorationSummary
from pm25.forest import fit_forest
from pm25.holdout import HoldoutSummary, holdout_digest, score_model
from pm25.preprocessing import iter_chronological_folds, make_preprocessor
from pm25.residuals import read_residuals
from pm25.ridge import fit_ridge
from pm25.sensitivity import analyze_reference_predictions, validation_settings
from pm25.targets import build_targets
from pm25.validation import ValidationSummary


MODEL_NAMES = {
    "ridge_local": "Ridge locale", "ridge_network": "Ridge con altre stazioni",
    "forest_local": "Random Forest locale", "forest_network": "Random Forest con altre stazioni",
    "boosting_local": "Boosting locale", "boosting_network": "Boosting con altre stazioni",
    "persistence": "Persistenza",
}


def number(value: int | float | None, *, signed: bool = False, digits: int = 2) -> str:
    if value is None:
        return "—"
    if isinstance(value, int):
        return f"{value:,}".replace(",", ".")
    return format(value, f"+.{digits}f" if signed else f".{digits}f").replace(".", ",")


def row(*cells) -> str:
    return "| " + " | ".join(str(cell) for cell in cells) + " |"


def training_validation_evidence(
    ridge: ValidationSummary, forest: ValidationSummary, boosting: ValidationSummary,
) -> dict[str, str]:
    """Present comparable train and validation MAE from the saved model fits."""
    models = (("ridge", ridge), ("forest", forest), ("boosting", boosting))
    if any(
        "training_mae" not in result or any("training_mae" not in fold for fold in result["folds"])
        for _, result in models
    ):
        raise ValueError("Missing training MAE. Rerun the three model evaluations and 'analyze-validation'.")

    overall_rows = []
    for family, result in models:
        for scope in ("local", "network"):
            train = result["training_mae"][scope]
            validation = result["overall"][scope]["mae"]
            overall_rows.append(row(
                MODEL_NAMES[f"{family}_{scope}"], number(train), number(validation),
                number(validation - train, signed=True),
            ))

    fold_rows = []
    for folds in zip(ridge["folds"], forest["folds"], boosting["folds"], strict=True):
        support = ("start", "end_exclusive", "training_rows", "validation_rows")
        if any(folds[0][key] != fold[key] for fold in folds[1:] for key in support):
            raise ValueError("Training and validation tables require matching chronological folds.")
        values = [
            f"{number(fold['training_mae'][scope])} → {number(fold[scope]['mae'])}"
            for fold in folds for scope in ("local", "network")
        ]
        fold_rows.append(row(date.fromisoformat(folds[0]["start"]).strftime("%d/%m/%Y"), *values))
    return {
        "training_row_uses": number(sum(fold["training_rows"] for fold in ridge["folds"])),
        "training_validation_rows": "\n".join(overall_rows),
        "training_validation_fold_rows": "\n".join(fold_rows),
    }


def image(figures: dict[str, bytes], key: str, alt: str, width: int = 430) -> str:
    png = figures[key]
    pixels_wide, pixels_high = unpack_from(">II", png, 16)
    height = round(width * pixels_high / pixels_wide)
    url = "data:image/png;base64," + b64encode(png).decode("ascii")
    return f'<img src="{url}" width="{width}pt" height="{height}pt" data-chart-height="{height}" alt="{escape(alt, quote=True)}">'


def format_scores(metrics: dict) -> str:
    return "\n".join(
        row(MODEL_NAMES[key], *(number(scores[metric]) for metric in ("n", "mae", "rmse", "bias", "r2")))
        for key, scores in metrics.items()
    )


def format_group_rows(groups: list[dict]) -> str:
    output = []
    for group in groups:
        label = BAND_LABELS.get(group["group"], group["group"])
        for family, model in (("ridge", "Ridge"), ("forest", "Random Forest"), ("boosting", "Boosting")):
            local = group["metrics"][f"{family}_local"]
            network = group["metrics"][f"{family}_network"]
            output.append(row(label, number(group["n"]), model, number(local["mae"]), number(network["mae"]),
                              number(network["mae"] - local["mae"], signed=True),
                              number(local["rmse"]), number(network["rmse"])))
    return "\n".join(output)


def format_ablation(ridge: dict, forest: dict, boosting: dict, sensitivity: dict) -> str:
    rows = []
    for family, model, reference in (
        ("ridge", "Ridge", ridge), ("forest", "Random Forest", forest), ("boosting", "Boosting", boosting),
    ):
        local = reference["overall"]["local"]["mae"]
        median = sensitivity["median_only"][family]["overall"]["network"]["mae"]
        network = reference["overall"]["network"]["mae"]
        rows.append(row(model, number(local), number(median), number(network),
                        number(median - local, signed=True), number(network - median, signed=True)))
    return "\n".join(rows)


def format_sensitivity(sensitivity: dict) -> str:
    rows = []
    for family, label in (("ridge", "Ridge · α"), ("boosting", "Boosting · foglie")):
        for setting, experiment in sorted(sensitivity[family].items(), key=lambda item: float(item[0])):
            pooled = experiment["overall"]
            rows.append(row(label, f"{float(setting):g}".replace(".", ","), number(pooled["local"]["mae"]),
                            number(pooled["network"]["mae"]), number(pooled["mae_change"], signed=True)))
    return "\n".join(rows)


def format_sensitivity_folds(sensitivity: dict) -> str:
    rows = []
    for family, label in (("ridge", "Ridge · α"), ("boosting", "Boosting · foglie")):
        for setting, result in sorted(sensitivity[family].items(), key=lambda item: float(item[0])):
            deltas = [number(fold["mae_change"], signed=True) for fold in result["folds"]]
            rows.append(row(label, f"{float(setting):g}".replace(".", ","), *deltas))
    for family, label in (("ridge", "Ridge · mediana"), ("boosting", "Boosting · mediana")):
        experiment = sensitivity["median_only"][family]
        rows.append(row(label, "—", *(number(fold["mae_change"], signed=True) for fold in experiment["folds"])))
    labels = [experiment["start"] for experiment in sensitivity["median_only"]["ridge"]["folds"]]
    return "\n".join([row("Modello", "Valore", *labels), row(":---", "---:", *(["---:"] * len(labels))), *rows])


def bounds_table(bounds: dict) -> str:
    return "\n".join(
        row(MODEL_NAMES[model], number(result["changed"]),
            *(f"{number(result['before'][key], digits=4)} → {number(result['after'][key], digits=4)}"
              for key in ("mae", "rmse")))
        for model, result in bounds.items()
    )


def bounds_fold_table(bounds: dict) -> str:
    return "\n".join(
        row(MODEL_NAMES[model], fold["start"], number(fold["n"]), number(fold["changed"]),
            *(number(fold["after"][key] - fold["before"][key], signed=True, digits=4) for key in ("mae", "rmse")))
        for model, result in bounds.items() for fold in result["folds"]
    )


def bounds_compact_table(bounds: dict, diagnostics: dict) -> str:
    return "\n".join(
        row(MODEL_NAMES[model], number(diagnostics["overall"][model]["negative"]), number(result["changed"]),
            *(number(result["after"][key] - result["before"][key], signed=True, digits=4) for key in ("mae", "rmse")))
        for model, result in bounds.items()
    )


ACF_REPORT_LAGS = (1, 6, 12, 24, 48)
ACF_TEXT_LAGS = (1, 6, 12, 23, 24, 25, 48)
STRONG_CORRELATION = 0.7


def profile_evidence(development: dict) -> dict[str, str]:
    """Prepare the cardinality, autocorrelation, correlation and extreme-value results for the report."""
    acf = development["autocorrelation"]
    acf_values = {f"acf_lag{lag}": number(acf["mean"][lag], digits=2) for lag in ACF_TEXT_LAGS}
    acf_rows = []
    for lag in ACF_REPORT_LAGS:
        values = [series[lag] for series in acf["by_station"].values()]
        acf_rows.append(row(
            lag, number(acf["mean"][lag], digits=2), number(min(values), digits=2), number(max(values), digits=2),
            "Sì" if lag in acf["model_lags"] else "No",
        ))
    correlation = development["feature_correlation"]
    columns, matrix = correlation["columns"], correlation["matrix"]
    pairs = sorted(
        ((abs(matrix[i][j]), columns[i], columns[j], matrix[i][j]) for i in range(len(columns)) for j in range(i)),
        reverse=True,
    )
    strong = [pair for pair in pairs if pair[0] >= STRONG_CORRELATION]
    coefficient = {(first, second): value for _, first, second, value in pairs}
    extremes = development["extremes"]
    above, limit, top = extremes["above_fence"], extremes["above_limit"], extremes["maximum"]
    categories = development["categorical_distinct"]
    return {
        **acf_values,
        **{f"distinct_{key}": number(summary["distinct"]) for key, summary in development["numeric"].items()},
        "acf_rows": "\n".join(acf_rows),
        "correlation_feature_count": number(len(columns)),
        "correlation_pair_count": number(len(pairs)),
        "correlation_strong_count": number(len(strong)),
        "correlation_rows": number(correlation["rows"]),
        "correlation_lag0_lag1": number(coefficient["pm25_lag_1h", "pm25_lag_0h"]),
        "correlation_lag0_median": number(coefficient["other_pm25_median", "pm25_lag_0h"]),
        "acf_lag6_variance_share": f"{100 * acf['mean'][6] ** 2:.0f}%",
        "correlation_pair_rows": "\n".join(
            row(FEATURE_LABELS[first], FEATURE_LABELS[second], number(value, signed=True)) for _, first, second, value in strong
        ),
        "wind_categories": number(categories["wind_direction"]),
        "extreme_fence": number(extremes["fence"], digits=1),
        "extreme_above": number(above["cases"]),
        "extreme_above_supported": number(above["supported"]),
        "extreme_above_unsupported": number(above["cases"] - above["supported"]),
        "extreme_above_supported_share": f"{100 * above['supported'] / above['cases']:.1f}".replace(".", ",") + "%",
        "extreme_limit": number(int(extremes["limit"])),
        "extreme_limit_cases": number(limit["cases"]),
        "extreme_limit_supported": number(limit["supported"]),
        "extreme_limit_unsupported": number(limit["cases"] - limit["supported"]),
        "extreme_max_value": number(int(top["value"])),
        "extreme_max_station": top["station"],
        "extreme_max_time": datetime.fromisoformat(top["time"]).strftime("%d/%m/%Y, %H:%M"),
        "extreme_max_previous": number(top["previous_hour"], digits=0),
        "extreme_max_others": number(top["other_stations_median"], digits=0),
        "impossible_total": number(sum(extremes["impossible"].values())),
    }


def search_evidence(search: dict) -> dict[str, str]:
    """Describe the validation search over Ridge penalties and boosting settings."""
    fixed = search["fixed_boosting"]
    candidates = search["boosting"]
    reference = (fixed["learning_rate"], fixed["max_leaf_nodes"], fixed["max_iter"])
    rows, summary = [], {}
    for scope, label in (("local", "Locale"), ("network", "Con altre stazioni")):
        ranked = sorted(candidates, key=lambda item: item[scope]["validation_mae"])
        position = next(
            rank for rank, item in enumerate(ranked, start=1)
            if (item["learning_rate"], item["max_leaf_nodes"], item["max_iter"]) == reference
        )
        shown = [(1, ranked[0]), (position, ranked[position - 1])] if position > 1 else [(1, ranked[0])]
        for rank, item in shown:
            marker = " (scelta iniziale)" if rank == position else ""
            rows.append(row(
                f"{label}{marker}", f"{rank} su {len(ranked)}", number(item["learning_rate"], digits=2),
                number(item["max_leaf_nodes"]), number(item["max_iter"]),
                number(item[scope]["validation_mae"]), number(item[scope]["training_mae"]),
            ))
        summary[scope] = (ranked[0][scope]["validation_mae"], ranked[position - 1][scope]["validation_mae"], position)
    curve = sorted(
        (item for item in candidates
         if item["learning_rate"] == fixed["learning_rate"] and item["max_leaf_nodes"] == fixed["max_leaf_nodes"]),
        key=lambda item: item["max_iter"],
    )
    best_stage = min(curve, key=lambda item: item["network"]["validation_mae"])
    last = curve[-1]
    plateau = [item["network"]["validation_mae"] for item in search["ridge"] if item["alpha"] <= 100]
    best_local = min(item["local"]["validation_mae"] for item in candidates)
    best_network = summary["network"][0]
    return {
        "search_rows": "\n".join(rows),
        "search_candidates": number(len(candidates)),
        "search_gain_network": number(summary["network"][1] - summary["network"][0]),
        "search_gain_local": number(summary["local"][1] - summary["local"][0]),
        "search_gain_share": f"{number(100 * (summary['network'][1] - summary['network'][0]) / summary['network'][1], digits=1)}%",
        "search_best_change": number(best_network - best_local, signed=True),
        "search_curve_minimum": number(best_stage["max_iter"]),
        "search_curve_train_first": number(curve[0]["network"]["training_mae"]),
        "search_curve_train_last": number(last["network"]["training_mae"]),
        "search_curve_validation_last": number(last["network"]["validation_mae"]),
        "search_curve_last_iterations": number(last["max_iter"]),
        "search_curve_validation_minimum": number(best_stage["network"]["validation_mae"]),
        "search_ridge_plateau": number(max(plateau) - min(plateau), digits=3),
        "search_ridge_worst": number(search["ridge"][-1]["network"]["validation_mae"] - search["ridge"][-2]["network"]["validation_mae"], signed=True),
        "search_ridge_alpha_max": f"{search['ridge'][-1]['alpha']:,.0f}".replace(",", "."),
        "search_ridge_alpha_min": f"{search['ridge'][0]['alpha']:g}".replace(".", ","),
        "search_ridge_alpha_flat": f"{search['ridge'][4]['alpha']:g}".replace(".", ","),
        "search_rates": ", ".join(f"{rate:g}".replace(".", ",") for rate in sorted({i["learning_rate"] for i in candidates})),
        "search_leaves": ", ".join(str(leaf) for leaf in sorted({i["max_leaf_nodes"] for i in candidates})),
        "search_iterations_min": number(min(i["max_iter"] for i in candidates)),
        "search_iterations_max": number(max(i["max_iter"] for i in candidates)),
        "search_ridge_count": number(len(search["ridge"])),
    }


def residual_evidence(residuals: dict, diagnostics: dict) -> dict[str, str]:
    """Summarize the shape and the spread of the final-test residuals."""
    rows, spreads = [], {}
    for model, details in residuals["models"].items():
        summary = details["summary"]
        rows.append(row(
            MODEL_NAMES[model], number(summary["mean"], signed=True), number(summary["median"], signed=True),
            number(summary["sd"]), number(summary["skewness"], signed=True), number(summary["excess_kurtosis"]),
            number(diagnostics["overall"][model]["r2"], digits=3),
        ))
        quintiles = details["by_predicted_quintile"]
        spreads[model] = (quintiles[0]["sd"], quintiles[-1]["sd"])
    return {
        "residual_rows": "\n".join(rows),
        "residual_sd_low": number(spreads["boosting_network"][0], digits=0),
        "residual_sd_high": number(spreads["boosting_network"][1], digits=0),
        "residual_sd_ratio": number(spreads["boosting_network"][1] / spreads["boosting_network"][0], digits=0),
    }


def code_excerpts() -> dict[str, str]:
    alignment = getsource(build_targets).splitlines()
    first = next(i for i, line in enumerate(alignment) if "for station, series in sorted(stations.items())" in line)
    last = next(i for i, line in enumerate(alignment) if line.lstrip().startswith("input_rows ="))
    bounds = getsource(analyze_reference_predictions).splitlines()
    bound_start = next(i for i, line in enumerate(bounds) if "clipped = np.maximum" in line)
    excerpts = {
        "target": ("targets.py", dedent("\n".join(alignment[first:last]))),
        "folds": ("preprocessing.py", getsource(iter_chronological_folds)),
        "preprocessor": ("preprocessing.py", getsource(make_preprocessor)),
        "ridge": ("ridge.py", getsource(fit_ridge)),
        "forest": ("forest.py", getsource(fit_forest)),
        "boosting": ("boosting.py", getsource(fit_boosting)),
        "bounds": ("sensitivity.py", dedent("\n".join(bounds[bound_start:bound_start + 5]))),
        "test_scores": ("holdout.py", getsource(score_model)),
    }
    return {f"code_{key}": f"```python {module}\n{code.rstrip()}\n```" for key, (module, code) in excerpts.items()}


def load_report_analysis(config: ProjectConfig, holdout: HoldoutSummary) -> tuple[dict, dict, dict, dict, dict]:
    directory = config.analysis_dir
    expected = {"archive_sha256": STATION_ARCHIVE_SHA256, "test_start": config.test_start.isoformat(),
                "horizon_hours": config.horizon_hours}
    development = read_analysis(directory / "development_diagnostics.json", expected, "analyze-data")
    predictions = directory / "holdout_predictions.csv.gz"
    if not predictions.is_file():
        raise ValueError(f"Missing {predictions}. Run 'uv run --locked pm25 diagnose-test'.")
    diagnostics = read_analysis(
        directory / "holdout_diagnostics.json",
        {"holdout_sha256": holdout_digest(holdout), "predictions_sha256": checksum(predictions)}, "diagnose-test",
    )
    sensitivity = read_analysis(
        directory / "validation_sensitivity.json",
        {**validation_settings(config), "archive_sha256": STATION_ARCHIVE_SHA256}, "analyze-validation",
    )
    search = read_analysis(
        directory / "hyperparameter_search.json",
        {**validation_settings(config), "archive_sha256": STATION_ARCHIVE_SHA256}, "tune-models",
    )
    residuals = read_residuals(directory / "residual_diagnostics.json", holdout, predictions)
    return development, diagnostics, sensitivity, search, residuals


def report_analysis(
    analysis: tuple[dict, dict, dict, dict, dict], exploration: ExplorationSummary,
    ridge: dict, forest: dict, boosting: dict, overview: dict[str, bytes],
) -> tuple[dict[str, bytes], dict]:
    development, diagnostics, sensitivity, search, residuals = analysis
    monthly = diagnostics["groups"]["month"]
    figures = render_report_figures(
        exploration, development, diagnostics, ridge, forest, boosting, sensitivity, search, residuals,
    )
    figures.update(overview)
    stats = development["numeric"]
    pm25 = stats["pm25"]
    tail = next((group for group in diagnostics["groups"]["band"] if group["group"] == "at_least_p99"), None)
    tail_note = ""
    if tail:
        scores = tail["metrics"]
        tail_note = (
            f"Nella fascia da P99 in su ({number(tail['n'])} casi), il MAE con le altre stazioni è "
            f"**{number(scores['ridge_network']['mae'])} µg/m<sup>3</sup>** per Ridge, "
            f"**{number(scores['forest_network']['mae'])} µg/m<sup>3</sup>** per la Random Forest e "
            f"**{number(scores['boosting_network']['mae'])} µg/m<sup>3</sup>** per il boosting."
        )
    ridge_worst_station = max(diagnostics["groups"]["station"], key=lambda group: group_mae_change(group, "ridge"))
    best_month = min(monthly, key=lambda group: group_mae_change(group, "boosting"))
    worst_month = max(monthly, key=lambda group: group_mae_change(group, "boosting"))
    median_gain = {
        model: reference["overall"]["local"]["mae"] - sensitivity["median_only"][model]["overall"]["network"]["mae"]
        for model, reference in (("ridge", ridge), ("forest", forest), ("boosting", boosting))
    }
    bounds = sensitivity["nonnegative_predictions"]
    improved = {
        model: sum(group_mae_change(group, model) < 0 for group in diagnostics["groups"]["station"])
        for model in ("ridge", "forest", "boosting")
    }
    result = {
        "intensity_p90_value": diagnostics["thresholds"]["p90"],
        "ridge_improved_stations": number(improved["ridge"]),
        "forest_improved_stations": number(improved["forest"]),
        "boosting_improved_stations": number(improved["boosting"]),
        **{
            f"peak_bias_{model}": number(tail["metrics"][f"{model}_network"]["bias"]) if tail else "—"
            for model in ("ridge", "forest", "boosting")
        },
        **{f"figure_{key}": image(figures, key, key.replace("_", " "),
                                  {"development_histograms": 355, "station_correlations": 355, "feature_correlations": 390, "permutation_importance": 390}.get(key, 430))
           for key in figures if key != "monthly_pm25"},
        "pm25_max": number(pm25["max"]),
        "pm25_p99": number(pm25["p99"]),
        "pm25_upper_iqr_cases": number(pm25["above_iqr_fence"]),
        "development_pair_count": number(development["bivariate"]["pm25_lag_0h"]["count"]),
        "intensity_p90": number(diagnostics["thresholds"]["p90"]),
        "intensity_p99": number(diagnostics["thresholds"]["p99"]),
        "intensity_training": number(diagnostics["thresholds"]["training_rows"]),
        "holdout_tail_note": tail_note,
        "ridge_worst_station": ridge_worst_station["group"],
        "ridge_worst_station_delta": number(group_mae_change(ridge_worst_station, "ridge"), signed=True),
        "boosting_best_month": best_month["group"],
        "boosting_worst_month": worst_month["group"],
        "boosting_best_month_delta": number(group_mae_change(best_month, "boosting"), signed=True),
        "boosting_worst_month_delta": number(group_mae_change(worst_month, "boosting"), signed=True),
        "ridge_median_gain": number(median_gain["ridge"]),
        "forest_median_gain": number(median_gain["forest"]),
        "boosting_median_gain": number(median_gain["boosting"]),
        "diagnostic_all_rows": format_scores(diagnostics["overall"]),
        "diagnostic_common_rows": format_scores(diagnostics["common"]),
        "ablation_rows": format_ablation(ridge, forest, boosting, sensitivity),
        "sensitivity_rows": format_sensitivity(sensitivity),
        "sensitivity_folds_table": format_sensitivity_folds(sensitivity),
        "bounds_rows": bounds_table(bounds),
        "bounds_compact_rows": bounds_compact_table(bounds, diagnostics),
        "bounds_fold_rows": bounds_fold_table(bounds),
        "negative_test_rows": "\n".join(
            row(MODEL_NAMES[model], number(scores["n"]), number(scores["negative"]), number(scores["min_prediction"]))
            for model, scores in diagnostics["overall"].items()
        ),
        "monthly_delta_rows": "\n".join(
            row(group["group"], number(group["n"]),
                *(number(group_mae_change(group, model), signed=True) for model in ("ridge", "forest", "boosting")))
            for group in monthly
        ),
        **profile_evidence(development),
        **search_evidence(search),
        **residual_evidence(residuals, diagnostics),
        **code_excerpts(),
        "station_pair_rows": "\n".join(
            row(pair["station_a"], pair["station_b"], number(pair["paired_hours"]), number(pair["pearson_r"]))
            for pair in development["station_pairs"]
        ),
        "station_box_rows": "\n".join(
            row(box["label"], *(number(box[key]) for key in ("n", "q1", "med", "q3", "outside")))
            for box in development["station_boxes"]
        ),
        "wind_rows": "\n".join(
            row("Mancante" if name == "(missing)" else name, number(count))
            for name, count in development["wind_counts"].items()
        ),
        "numeric_rows": "\n".join(
            row(VARIABLE_NAMES[key], *(number(summary.get(col)) for col in
                ("observed", "missing", "distinct", "mean", "sd", "q1", "median", "q3", "p99"))) for key, summary in stats.items()
        ),
        "numeric_compact_rows": "\n".join(
            row(VARIABLE_NAMES[key], *(number(summary.get(col)) for col in
                ("observed", "missing", "mean", "sd", "q1", "median", "q3", "p99"))) for key, summary in stats.items()
        ),
        "tail_rows": "\n".join(
            row(VARIABLE_NAMES[key], *(number(summary.get(col)) for col in
                ("min", "p01", "p90", "max", "skewness", "excess_kurtosis", "below_iqr_fence", "above_iqr_fence")))
            for key, summary in stats.items()
        ),
        **{f"holdout_{group}_rows": format_group_rows(rows) for group, rows in diagnostics["groups"].items()},
    }
    if set(diagnostics["overall"]) != set(MODEL_COLUMNS):
        raise ValueError("The diagnostic models do not match the report configurations.")
    return figures, result
