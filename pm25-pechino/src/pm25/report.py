"""Render the Markdown report with the saved quality checks."""

from datetime import date, datetime, timedelta
from math import isclose
from pathlib import Path
from statistics import median
from string import Template
from tempfile import TemporaryDirectory

from pm25.components import INPUT_COMPONENTS, STATION_PREFIX
from pm25.baselines import BaselineSummary
from pm25.boosting import BoostingSummary
from pm25.config import ProjectConfig
from pm25.data_checks import DataSummary
from pm25.evidence import output_blocks
from pm25.exploration import ExplorationSummary
from pm25.features import FeatureSummary
from pm25.components import read_components
from pm25.forest import ForestSummary
from pm25.knn import KnnSummary
from pm25.holdout import HoldoutSummary
from pm25.preprocessing import PreprocessingSummary
from pm25.alerts import read_alerts
from pm25.importance import read_importance
from pm25.overview_figures import render_overview_figures
from pm25.report_details import image, load_report_analysis, month_name, report_analysis, training_validation_evidence
from pm25.report_evidence import interval_rows, period_shift_rows
from pm25.report_layout import write_report_pdf
from pm25.results import SavedResults
from pm25.ridge import RidgeSummary
from pm25.targets import TargetSummary
from pm25.validation import ValidationSummary


def format_count(count: int) -> str:
    return f"{count:,}".replace(",", ".")


def format_share(share: float) -> str:
    return f"{share:.2%}".replace(".", ",")


def describe_station_associations(exploration: ExplorationSummary) -> str:
    pairs = sorted(
        ((r, pair) for pair in exploration["station_pairs"] if (r := pair["pearson_r"]) is not None),
        key=lambda item: item[0],
    )
    if not pairs:
        return "Per ogni coppia servono misure contemporanee e variabili in entrambe le stazioni."

    low, lowest = pairs[0]
    high, highest = pairs[-1]
    central = median(coefficient for coefficient, _ in pairs)
    low_text, high_text, median_text = (f"{value:.2f}".replace(".", ",") for value in (low, high, central))
    return (
        f"Tra le **{len(pairs)} coppie** con correlazione definita, i valori vanno da "
        f"**{low_text}** ({lowest['station_a']} e {lowest['station_b']}, "
        f"{format_count(lowest['paired_hours'])} ore in comune) a "
        f"**{high_text}** ({highest['station_a']} e {highest['station_b']}, "
        f"{format_count(highest['paired_hours'])} ore in comune). La mediana è **{median_text}**."
    )


def format_validation_blocks(baseline: BaselineSummary) -> str:
    rows = []
    for block in baseline["blocks"]:
        start = date.fromisoformat(block["start"])
        last_day = date.fromisoformat(block["end_exclusive"]) - timedelta(days=1)
        period = (
            f"{start:%d/%m}–{last_day:%d/%m/%y}" if start.year == last_day.year
            else f"{start:%d/%m/%y} – {last_day:%d/%m/%y}"
        )
        coverage = format_share(block["coverage"]) if block["coverage"] is not None else "—"
        mae = f"{block['mae']:.2f}".replace(".", ",") if block["mae"] is not None else "—"
        rows.append(
            f"| {period} | {format_count(block['observed_targets'])} | "
            f"{format_count(block['scored'])} | {coverage} | {mae} |"
        )
    return "\n".join(rows)


def format_feature_coverage(features: FeatureSummary) -> str:
    labels = {
        **{
            f"pm25_lag_{lag}h": "PM₂.₅ locale all'emissione" if lag == 0 else f"PM₂.₅ locale, {lag} ore prima"
            for lag in features["pm25_lags"]
        },
        **{
            name: f"PM₂.₅ a {name.removeprefix(STATION_PREFIX)} all'emissione"
            for name in features["network_columns"] if name.startswith(STATION_PREFIX)
        },
    }
    return "\n".join(
        f"| {label} | {format_count(features['missing_by_column'][column])} | "
        f"{format_share(features['missing_by_column'][column] / features['rows'])} |"
        for column, label in labels.items()
    )


def format_preprocessing_blocks(preprocessing: PreprocessingSummary) -> str:
    return "\n".join(
        f"| {date.fromisoformat(fold['start']):%d/%m/%Y} | {format_count(fold['training_rows'])} | "
        f"{format_count(fold['validation_rows'])} | "
        f"{format_count(fold['local']['validation_missing_before'])} → {fold['local']['validation_nonfinite_after']} | "
        f"{format_count(fold['network']['validation_missing_before'])} → {fold['network']['validation_nonfinite_after']} |"
        for fold in preprocessing["folds"]
    )


def format_model_blocks(summary: ValidationSummary) -> str:
    rows = []
    for fold in summary["folds"]:
        start = date.fromisoformat(fold["start"])
        last_day = date.fromisoformat(fold["end_exclusive"]) - timedelta(days=1)
        metrics = f"{fold['local']['mae']:.2f} | {fold['network']['mae']:.2f} | {fold['mae_change']:+.2f}"
        period = (
            f"{start:%d/%m}–{last_day:%d/%m/%y}" if start.year == last_day.year
            else f"{start:%d/%m/%y}–{last_day:%d/%m/%y}"
        )
        rows.append(
            f"| {period} | {format_count(fold['validation_rows'])} | {metrics.replace('.', ',')} |"
        )
    return "\n".join(rows)


def format_ridge_comparison(ridge: RidgeSummary) -> str:
    overall = ridge["overall"]
    common = ridge["common_with_persistence"]
    rows = []
    for label, model in (("Ridge locale", "local"), ("Ridge con altre stazioni", "network")):
        rows.append((
            f"| {label} | {overall[model]['mae']:.2f} | {overall[model]['rmse']:.2f} | "
            f"{common[model]['mae']:.2f} | {common[model]['rmse']:.2f} |"
        ).replace(".", ","))
    persistence = common["persistence"]
    rows.append(f"| Persistenza | — | — | {persistence['mae']:.2f} | {persistence['rmse']:.2f} |".replace(".", ","))
    return "\n".join(rows)


def format_validation_comparison(
    ridge: RidgeSummary, forest: ForestSummary, boosting: BoostingSummary, knn: KnnSummary,
) -> str:
    rows = []
    for label, summary in (
        ("Ridge", ridge), ("Random Forest", forest), ("Gradient boosting", boosting), ("k-NN pesato", knn),
    ):
        local = summary["overall"]["local"]
        network = summary["overall"]["network"]
        metrics = (
            f"{local['mae']:.2f} | {network['mae']:.2f} | {summary['overall']['mae_change']:+.2f} | "
            f"{local['rmse']:.2f} | {network['rmse']:.2f}"
        )
        rows.append(f"| {label} | {metrics.replace('.', ',')} |")
    return "\n".join(rows)


def format_holdout_comparison(holdout: HoldoutSummary) -> str:
    rows = []
    for label, scores in (
        ("Ridge", holdout["ridge"]), ("Random Forest", holdout["forest"]), ("Boosting", holdout["boosting"]),
        ("k-NN", holdout["knn"]),
    ):
        for inputs, configuration in (("locale", "local"), ("con altre stazioni", "network")):
            overall = scores["overall"][configuration]
            common = scores["common"][configuration]
            metrics = f"{overall['mae']:.2f} | {overall['rmse']:.2f} | {common['mae']:.2f} | {common['rmse']:.2f}"
            rows.append(f"| {label} {inputs} | {metrics.replace('.', ',')} |")
    persistence = holdout["persistence"]
    metrics = f"{persistence['mae']:.2f} | {persistence['rmse']:.2f}"
    rows.append(f"| Persistenza | — | — | {metrics.replace('.', ',')} |")
    return "\n".join(rows)


def build_report(
    config: ProjectConfig, summary: DataSummary, exploration: ExplorationSummary,
    targets: TargetSummary, baseline: BaselineSummary, features: FeatureSummary,
    preprocessing: PreprocessingSummary, ridge: RidgeSummary, forest: ForestSummary, boosting: BoostingSummary,
    knn: KnnSummary, holdout: HoldoutSummary,
    *, edition: str = "compact",
) -> Path:
    """Build the PDF and publish it only after rendering succeeds."""
    report = config.report
    missing_rows = []
    missing_by_column = summary["missing_by_column"]
    for column, counts in missing_by_column.items():
        if counts["total"]:
            missing_rows.append(
                f"| {column} | {format_count(counts['na'])} | "
                f"{format_count(counts['blank'])} | {format_count(counts['total'])} | "
                f"{format_share(counts['share'])} |"
            )

    target_missing = missing_by_column["PM2.5"]
    development_missing = summary["development_pm25_missing"]
    missing_runs = summary["development_pm25_runs"]
    start = datetime.fromisoformat(summary["start"])
    end = datetime.fromisoformat(summary["end"])
    station_hours = summary["hours_by_station"].values()
    split = summary["observation_split"]
    development = split["development"]
    test = split["test"]
    missing_count = development_missing["overall"]["missing_count"]
    if (
        exploration["development_rows"] != development["row_count"]
        or exploration["overall"]["observed"] != development["row_count"] - missing_count
    ):
        raise ValueError("The quality and exploration counts disagree. Rerun inspect-data and explore-data.")
    peak_month, peak_p90 = max(
        ((month, stats["p90"]) for month, stats in exploration["monthly"].items() if stats["p90"] is not None),
        key=lambda item: item[1],
    )
    timestamp_format = "%d/%m/%Y %H:%M"
    if targets["input_rows"] != summary["row_count"]:
        raise ValueError("The quality and target counts disagree. Rerun inspect-data and build-targets.")
    development_targets = targets["development"]
    if baseline["development_examples"] != development_targets["candidates"]:
        raise ValueError("The baseline and target counts disagree. Rerun build-targets and evaluate-persistence.")
    if features["rows"] != development_targets["candidates"] or features["observed_targets"] != development_targets["available"]:
        raise ValueError("The feature and target counts disagree. Rerun build-targets and build-features.")
    if preprocessing["feature_rows"] != features["rows"] or [
        (fold["start"], fold["end_exclusive"], fold["validation_rows"]) for fold in preprocessing["folds"]
    ] != [
        (block["start"], block["end_exclusive"], block["observed_targets"]) for block in baseline["blocks"]
    ]:
        raise ValueError("The preprocessing and validation counts disagree. Rerun evaluate-persistence and audit-preprocessing.")
    first_fold = preprocessing["folds"][0]
    baseline_total = baseline["overall"]
    ridge_common = ridge["common_with_persistence"]
    fold_fields = ("start", "end_exclusive", "training_rows", "validation_rows")
    training_and_validation = [tuple(fold[key] for key in fold_fields) for fold in preprocessing["folds"]]
    persistence_counts = [block["scored"] for block in baseline["blocks"]]
    for name, result in (("Ridge", ridge), ("Random forest", forest), ("Gradient boosting", boosting), ("k-NN", knn)):
        common = result["common_with_persistence"]
        if (
            result["feature_rows"] != features["rows"]
            or [tuple(fold[key] for key in fold_fields) for fold in result["folds"]] != training_and_validation
            or [fold["common_rows"] for fold in result["folds"]] != persistence_counts
            or common["rows"] != baseline_total["scored"]
            or any(
                baseline_total[metric] is None
                or not isclose(common["persistence"][metric], baseline_total[metric])
                for metric in ("mae", "rmse")
            )
        ):
            raise ValueError(f"{name} results disagree with the preprocessing or persistence summary. Rerun evaluation.")
    boosting_common = boosting["common_with_persistence"]
    boosting_local = boosting["overall"]["local"]
    boosting_network = boosting["overall"]["network"]
    if (
        holdout["candidates"] != targets["test_candidates"]
        or holdout["missing_target_rows"] != targets["test_missing_rows"]
        or holdout["origins_crossing_cutoff"] != targets["origins_crossing_cutoff"]
        or holdout["training_rows"] + holdout["embargoed_targets"] != development_targets["available"]
    ):
        raise ValueError("The final-test counts disagree with the target audit. Rerun evaluate-test.")
    holdout_ridge = holdout["ridge"]["overall"]
    holdout_boosting = holdout["boosting"]["overall"]
    boundary_text = ""
    if example := targets["boundary_example"]:
        origin = datetime.fromisoformat(example["forecast_time"]).strftime(timestamp_format)
        target = datetime.fromisoformat(example["target_time"]).strftime(timestamp_format)
        boundary_text = (
            f"Per esempio, a **{example['station']}** la previsione emessa il **{origin}** "
            f"riguarda una misura del **{target}** e appartiene quindi al test finale."
        )
    long_run_text = ""
    if missing_runs["hours"]:
        long_run_hours = sum(missing_runs["by_duration"][band]["hours"] for band in ("6-23", "24+"))
        long_run_share = format_share(long_run_hours / missing_runs["hours"])
        long_run_text = (
            f"Le sequenze di almeno sei ore raccolgono **{format_count(long_run_hours)} ore** "
            f"senza misura ({long_run_share} del totale). "
        )
    longest_run_text = "Nel periodo di sviluppo non sono emerse sequenze di misure mancanti."
    if longest := missing_runs["longest"]:
        run_start = datetime.fromisoformat(longest["start"]).strftime(timestamp_format)
        run_end = datetime.fromisoformat(longest["end"]).strftime(timestamp_format)
        longest_run_text = (
            f"La sequenza più lunga dura **{format_count(longest['hours'])} ore** a "
            f"**{longest['station']}**, dal {run_start} al {run_end}, estremi inclusi."
        )
    source_path = report.compact_source if edition == "compact" and report.compact_source else report.source
    source_text = source_path.read_text(encoding="utf-8")
    analysis = load_report_analysis(config, holdout)
    development_analysis, diagnostics, sensitivity, _, residuals = analysis
    results = SavedResults(
        summary, exploration, targets, baseline, features, preprocessing, ridge, forest, boosting, knn, holdout
    )
    overview = render_overview_figures(
        config, results, sensitivity, diagnostics, residuals, read_importance(config),
        read_alerts(config, holdout), read_components(config),
    )
    figures, analysis_values = report_analysis(analysis, exploration, ridge, forest, boosting, knn, overview)
    monthly_image = image(
        figures, "monthly_pm25", "Mediana e novantesimo percentile mensile del PM₂.₅ nello sviluppo",
        width=390 if edition == "compact" else 430,
    )
    monthly_figure = figures.pop("monthly_pm25")
    references_title = "\n# Riferimenti e uso dell'IA"
    if edition == "compact" and report.compact_source:
        _, references = report.source.read_text(encoding="utf-8").rsplit(references_title, 1)
        source_text = f"{source_text.rstrip()}\n{references_title}{references}"
    source = Template(source_text)
    evidence = {
        **output_blocks(config, results, development_analysis, diagnostics, residuals),
        **training_validation_evidence(ridge, forest, boosting),
        "period_shift_rows": period_shift_rows(config, baseline, holdout, analysis_values["intensity_p90_value"]),
        "interval_rows": interval_rows(config, holdout),
    }
    try:
        markdown = source.substitute(
            horizon_hours=config.horizon_hours,
            test_start=config.test_start.strftime("%d/%m/%Y"),
            primary_metric=config.primary_metric,
            row_count=format_count(summary["row_count"]),
            column_count=summary["column_count"],
            station_count=summary["station_count"],
            first_timestamp=start.strftime("%d/%m/%Y, %H:%M"),
            last_timestamp=end.strftime("%d/%m/%Y, %H:%M"),
            development_count=format_count(development["row_count"]),
            development_start=datetime.fromisoformat(development["start"]).strftime(timestamp_format),
            development_end=datetime.fromisoformat(development["end"]).strftime(timestamp_format),
            test_count=format_count(test["row_count"]),
            test_first_hour=datetime.fromisoformat(test["start"]).strftime(timestamp_format),
            test_last_hour=datetime.fromisoformat(test["end"]).strftime(timestamp_format),
            expected_station_hours=format_count(sum(counts["expected"] for counts in station_hours)),
            observed_station_hours=format_count(sum(counts["observed"] for counts in station_hours)),
            duplicate_station_hours=format_count(sum(counts["duplicate_keys"] for counts in station_hours)),
            missing_station_hours=format_count(sum(counts["missing"] for counts in station_hours)),
            outside_station_hours=format_count(sum(counts["outside_calendar"] for counts in station_hours)),
            missing_table_rows="\n".join(missing_rows),
            target_missing_count=format_count(target_missing["total"]),
            target_missing_share=format_share(target_missing["share"]),
            development_missing_count=format_count(missing_count),
            development_missing_share=format_share(development_missing["overall"]["share"]),
            missing_run_rows="\n".join(
                f"| {duration} | {format_count(counts['runs'])} | {format_count(counts['hours'])} |"
                for duration, counts in missing_runs["by_duration"].items()
            ),
            missing_run_findings=long_run_text + longest_run_text,
            exploration_observed=format_count(exploration["overall"]["observed"]),
            exploration_median=f"{exploration['overall']['median']:.1f}".replace(".", ","),
            exploration_p90=f"{exploration['overall']['p90']:.1f}".replace(".", ","),
            exploration_peak_month=month_name(peak_month),
            exploration_peak_p90=f"{peak_p90:.1f}".replace(".", ","),
            monthly_figure=monthly_image,
            station_associations=describe_station_associations(exploration),
            target_candidates=format_count(development_targets["candidates"]),
            targets_available=format_count(development_targets["available"]),
            target_missing_measurement=format_count(development_targets["missing_value"]),
            target_missing_row=format_count(development_targets["missing_row"]),
            target_test_candidates=format_count(targets["test_candidates"]),
            target_test_missing_rows=format_count(targets["test_missing_rows"]),
            target_crossings=format_count(targets["origins_crossing_cutoff"]),
            target_outside_calendar=format_count(targets["outside_calendar"]),
            target_boundary_example=boundary_text,
            persistence_blocks=format_validation_blocks(baseline),
            persistence_observed=format_count(baseline_total["observed_targets"]),
            persistence_scored=format_count(baseline_total["scored"]),
            persistence_missing_origin=format_count(baseline_total["missing_at_origin"]),
            persistence_coverage=format_share(baseline_total["coverage"]),
            persistence_mae=f"{baseline_total['mae']:.2f}".replace(".", ","),
            persistence_rmse=f"{baseline_total['rmse']:.2f}".replace(".", ","),
            feature_rows=format_count(features["rows"]),
            local_feature_count=len(features["local_columns"]),
            network_feature_count=len(features["local_columns"]) + INPUT_COMPONENTS,
            feature_lags=", ".join(str(lag) for lag in features["pm25_lags"]),
            feature_coverage_rows=format_feature_coverage(features),
            preprocessing_blocks=format_preprocessing_blocks(preprocessing),
            first_preprocess_issue=datetime.fromisoformat(first_fold["first_validation_forecast"]).strftime(timestamp_format),
            first_preprocess_last_label=datetime.fromisoformat(first_fold["last_training_target"]).strftime(timestamp_format),
            first_preprocess_gap=format_count(first_fold["embargoed_targets"]),
            first_preprocess_median=f"{first_fold['local']['training_pm25_median']:.1f}".replace(".", ","),
            ridge_alpha=f"{ridge['alpha']:g}".replace(".", ","),
            ridge_blocks=format_model_blocks(ridge),
            ridge_comparison=format_ridge_comparison(ridge),
            ridge_validation_rows=format_count(sum(fold["validation_rows"] for fold in ridge["folds"])),
            ridge_mae_change=f"{ridge['overall']['mae_change']:+.2f}".replace(".", ","),
            ridge_common_rows=format_count(ridge_common["rows"]),
            ridge_local_vs_persistence=f"{ridge_common['local']['mae'] - ridge_common['persistence']['mae']:+.2f}".replace(".", ","),
            ridge_network_vs_persistence=f"{ridge_common['network']['mae'] - ridge_common['persistence']['mae']:+.2f}".replace(".", ","),
            boosting_rounds=boosting["parameters"]["max_iter"],
            boosting_leaves=boosting["parameters"]["max_leaf_nodes"],
            boosting_learning_rate=f"{boosting['parameters']['learning_rate']:g}".replace(".", ","),
            boosting_blocks=format_model_blocks(boosting),
            validation_comparison=format_validation_comparison(ridge, forest, boosting, knn),
            knn_neighbors=knn["parameters"]["n_neighbors"],
            forest_trees=forest["parameters"]["n_estimators"],
            forest_leaf_rows=forest["parameters"]["min_samples_leaf"],
            forest_mae_change=f"{forest['overall']['mae_change']:+.2f}".replace(".", ","),
            holdout_forest_mae_change=f"{holdout['forest']['overall']['mae_change']:+.2f}".replace(".", ","),
            holdout_forest_relative_change=format_share(
                holdout["forest"]["overall"]["mae_change"] / holdout["forest"]["overall"]["local"]["mae"]
            ),
            boosting_rmse_change=f"{boosting_network['rmse'] - boosting_local['rmse']:+.2f}".replace(".", ","),
            boosting_local_common_mae=f"{boosting_common['local']['mae']:.2f}".replace(".", ","),
            boosting_network_common_mae=f"{boosting_common['network']['mae']:.2f}".replace(".", ","),
            holdout_first_target=datetime.fromisoformat(holdout["first_target"]).strftime(timestamp_format),
            holdout_last_target=datetime.fromisoformat(holdout["last_target"]).strftime(timestamp_format),
            holdout_first_forecast=datetime.fromisoformat(holdout["first_forecast"]).strftime(timestamp_format),
            holdout_last_training_target=datetime.fromisoformat(holdout["last_training_target"]).strftime(timestamp_format),
            holdout_training_rows=format_count(holdout["training_rows"]),
            holdout_embargoed_targets=format_count(holdout["embargoed_targets"]),
            holdout_candidates=format_count(holdout["candidates"]),
            holdout_observed=format_count(holdout["observed_targets"]),
            holdout_missing_values=format_count(holdout["missing_target_values"]),
            holdout_missing_rows=format_count(holdout["missing_target_rows"]),
            holdout_common=format_count(holdout["common_rows"]),
            holdout_common_share=format_share(holdout["common_rows"] / holdout["observed_targets"]),
            holdout_comparison=format_holdout_comparison(holdout),
            holdout_ridge_mae_change=f"{holdout_ridge['mae_change']:+.2f}".replace(".", ","),
            holdout_boosting_mae_change=f"{holdout_boosting['mae_change']:+.2f}".replace(".", ","),
            holdout_knn_mae_change=f"{holdout['knn']['overall']['mae_change']:+.2f}".replace(".", ","),
            holdout_knn_relative_change=format_share(
                holdout["knn"]["overall"]["mae_change"] / holdout["knn"]["overall"]["local"]["mae"]
            ),
            holdout_boosting_rmse_change=(
                f"{holdout_boosting['network']['rmse'] - holdout_boosting['local']['rmse']:+.2f}"
            ).replace(".", ","),
            holdout_ridge_relative_change=format_share(holdout_ridge["mae_change"] / holdout_ridge["local"]["mae"]),
            holdout_boosting_relative_change=format_share(holdout_boosting["mae_change"] / holdout_boosting["local"]["mae"]),
            holdout_boosting_network_common_mae=f"{holdout['boosting']['common']['network']['mae']:.2f}".replace(".", ","),
            holdout_persistence_mae=f"{holdout['persistence']['mae']:.2f}".replace(".", ","),
            holdout_missing_value_share=format_share(holdout["missing_target_values"] / holdout["candidates"]),
            **evidence,
            **analysis_values,
        )
    except KeyError as error:
        raise ValueError(f"Unknown report placeholder {error} in {source_path}.") from error

    output = report.output.with_stem(report.output.stem + "_estesa") if edition == "extended" else report.output
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp_dir:
        staged_pdf = Path(temp_dir) / output.name
        write_report_pdf(
            markdown, staged_pdf, cover=report.cover, font_dir=report.font_dir, extended=edition == "extended",
            keep_tables=edition == "compact",
        )
        figure_path = config.exploration_summary.with_suffix(".png")
        with TemporaryDirectory(dir=figure_path.parent) as figure_temp_dir:
            staged_figure = Path(figure_temp_dir) / figure_path.name
            staged_figure.write_bytes(monthly_figure)
            staged_figure.replace(figure_path)
        if figures:
            figure_dir = config.analysis_dir / "figures"
            figure_dir.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=figure_dir) as figure_temp_dir:
                for name, png in figures.items():
                    staged_figure = Path(figure_temp_dir) / f"{name}.png"
                    staged_figure.write_bytes(png)
                    staged_figure.replace(figure_dir / staged_figure.name)
        staged_pdf.replace(output)
    return output
