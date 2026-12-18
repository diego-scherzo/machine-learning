"""Command-line interface for the PM2.5 forecasting project."""

import argparse
import json
from contextlib import closing
from importlib.metadata import version
from pathlib import Path
from zipfile import BadZipFile

from pandas import DataFrame

from pm25.alert_levels import FILE_NAME as LEVELS_FILE, level_lines, select_alert_levels
from pm25.alerts import FILE_NAME as ALERTS_FILE, LABELS, alert_lines, analyze_alerts, sweep_lines
from pm25.analysis import analyze_development, analyze_holdout, write_holdout_diagnostics
from pm25.baselines import evaluate_persistence, write_baseline
from pm25.boosting import evaluate_boosting
from pm25.components import FILE_NAME as COMPONENTS_FILE, analyze_components, component_lines
from pm25.config import ProjectConfig, load_config
from pm25.console_output import (
    band_change_lines, diagnosis_lines, missing_target_lines, print_baseline, print_data_summary,
    print_development_profile, print_exploration, print_feature_summary, print_holdout, print_preprocessing,
    print_target_summary, print_uncertainty, print_validation, residual_autocorrelation_lines, station_change_lines,
)
from pm25.data import (
    STATION_ARCHIVE_SHA256, STATION_CALENDAR_END, STATION_CALENDAR_START, iter_station_rows, prepare_station_archive,
)
from pm25.data_checks import read_summary, summarize_rows, write_summary
from pm25.exploration import explore_pm25, read_exploration, write_exploration
from pm25.features import FeatureSummary, read_features, write_features
from pm25.forest import evaluate_forest
from pm25.holdout import build_holdout_features, evaluate_holdout, read_holdout
from pm25.importance import FILE_NAME as IMPORTANCE_FILE, analyze_importance, importance_lines
from pm25.knn import evaluate_knn, neighbor_lines
from pm25.logistic import FILE_NAME as LOGISTIC_FILE, evaluate_logistic, logistic_lines
from pm25.preprocessing import audit_preprocessing, load_development_features, write_preprocessing
from pm25.residuals import diagnose_residuals
from pm25.results import read_model_validation, read_results
from pm25.ridge import evaluate_ridge
from pm25.sensitivity import analyze_validation
from pm25.targets import iter_development_targets, read_targets, write_targets
from pm25.tuning import search_settings
from pm25.uncertainty import estimate_uncertainty
from pm25.validation import ValidationSummary, write_evaluation


def read_development(config: ProjectConfig) -> tuple[FeatureSummary, DataFrame]:
    features = read_features(
        config.feature_summary, horizon_hours=config.horizon_hours,
        test_start=config.test_start, pm25_lags=config.pm25_lags,
    )
    return features, load_development_features(config.feature_summary, features)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="pm25",
        description="Forecast PM2.5 at Beijing monitoring stations.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {version('pm25-pechino')}",
    )
    parser.add_argument("--config", type=Path, default=Path("config.toml"), help="Path to config.toml.")
    subcommands = parser.add_subparsers(dest="command")
    # Registered in pipeline order: each command reads only what the ones above it have written.
    subcommands.add_parser("inspect-data", help="Check the original station data and save the quality summary.")
    subcommands.add_parser("explore-data", help="Explore PM2.5 measurements in the development period.")
    subcommands.add_parser("build-targets", help="Align development PM2.5 targets with the forecast horizon.")
    subcommands.add_parser("evaluate-persistence", help="Score persistence on the development validation blocks.")
    subcommands.add_parser("build-features", help="Build matched local and cross-station development inputs.")
    subcommands.add_parser("analyze-data", help="Summarize development distributions and bivariate diagnostics.")
    subcommands.add_parser("analyze-components", help="Summarise how the stations move together with a PCA of development PM2.5.")
    subcommands.add_parser("audit-preprocessing", help="Fit and verify the input preprocessing within each training block.")
    subcommands.add_parser("evaluate-ridge", help="Compare both Ridge configurations on development validation data.")
    subcommands.add_parser("evaluate-forest", help="Compare both random forest configurations on validation data.")
    subcommands.add_parser("evaluate-boosting", help="Compare both gradient boosting configurations on validation data.")
    subcommands.add_parser("evaluate-knn", help="Compare both k-nearest-neighbour configurations on validation data.")
    subcommands.add_parser("evaluate-logistic", help="Validate the logistic regression that estimates the probability of an event.")
    subcommands.add_parser("select-alert-levels", help="Choose on validation the level at which each method raises an alert.")
    subcommands.add_parser("analyze-validation", help="Explore model settings and the zero bound on development folds.")
    subcommands.add_parser("analyze-importance", help="Measure which inputs the fitted models rely on, on validation data.")
    subcommands.add_parser("tune-models", help="Search Ridge and boosting settings on the validation blocks only.")
    subcommands.add_parser("evaluate-test", help="Evaluate the validated model configurations on the final chronological test.")
    subcommands.add_parser("estimate-uncertainty", help="Bootstrap paired final-test MAE changes in blocks of days.")
    subcommands.add_parser("diagnose-test", help="Reproduce fixed-model forecasts and diagnose final-test errors.")
    subcommands.add_parser("diagnose-residuals", help="Diagnose the residuals of the saved final-test forecasts.")
    subcommands.add_parser("diagnose-alerts", help="Evaluate simulated alerts on saved test forecasts, at the validated levels.")
    report_parser = subcommands.add_parser("build-report", help="Build a report edition from saved results.")
    report_parser.add_argument("--edition", choices=("compact", "extended"), default="compact")
    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return

    try:
        config = load_config(args.config)
        if args.command == "inspect-data":
            archive_path = prepare_station_archive(config.raw_dir)
            with closing(iter_station_rows(archive_path)) as rows:
                summary = summarize_rows(
                    rows,
                    archive_sha256=STATION_ARCHIVE_SHA256,
                    calendar_start=STATION_CALENDAR_START,
                    calendar_end=STATION_CALENDAR_END,
                    test_start=config.test_start,
                )
            write_summary(config.quality_summary, summary)
            print_data_summary(archive_path, summary)
            print(f"Quality summary written to {config.quality_summary}")
        elif args.command == "explore-data":
            archive_path = prepare_station_archive(config.raw_dir)
            with closing(iter_station_rows(archive_path)) as rows:
                exploration = explore_pm25(rows, test_start=config.test_start)
            write_exploration(config.exploration_summary, exploration)
            print_exploration(exploration)
            print(f"Exploration summary written to {config.exploration_summary}")
        elif args.command == "build-targets":
            archive_path = prepare_station_archive(config.raw_dir)
            with closing(iter_station_rows(archive_path)) as rows:
                targets = write_targets(
                    config.target_summary, rows, horizon_hours=config.horizon_hours, test_start=config.test_start
                )
            print_target_summary(targets)
            print(f"Target summary written to {config.target_summary}")
            print(f"Development examples written to {config.target_summary.with_suffix('.csv.gz')}")
        elif args.command == "evaluate-persistence":
            targets = read_targets(
                config.target_summary, horizon_hours=config.horizon_hours, test_start=config.test_start
            )
            archive_path = prepare_station_archive(config.raw_dir)
            with (
                closing(iter_station_rows(archive_path)) as rows,
                closing(iter_development_targets(config.target_summary)) as examples,
            ):
                baseline = evaluate_persistence(
                    rows, examples, horizon_hours=config.horizon_hours,
                    test_start=config.test_start, validation_starts=config.validation_starts,
                )
            if baseline["development_examples"] != targets["development"]["candidates"]:
                raise ValueError("The target file and its summary counts disagree. Rerun build-targets.")
            write_baseline(config.persistence_summary, baseline)
            print_baseline(baseline)
            print(f"Persistence summary written to {config.persistence_summary}")
        elif args.command == "build-features":
            targets = read_targets(
                config.target_summary, horizon_hours=config.horizon_hours, test_start=config.test_start
            )
            archive_path = prepare_station_archive(config.raw_dir)
            with (
                closing(iter_station_rows(archive_path)) as rows,
                closing(iter_development_targets(config.target_summary)) as examples,
            ):
                features = write_features(
                    config.feature_summary, rows, examples, horizon_hours=config.horizon_hours,
                    test_start=config.test_start, pm25_lags=config.pm25_lags,
                    expected_rows=targets["development"]["candidates"],
                    expected_observed_targets=targets["development"]["available"],
                )
            print_feature_summary(features)
            print(f"Feature summary written to {config.feature_summary}")
            print(f"Development features written to {config.feature_summary.with_suffix('.csv.gz')}")
        elif args.command == "analyze-data":
            features, frame = read_development(config)
            quality = read_summary(config.quality_summary, test_start=config.test_start)
            exploration = read_exploration(config.exploration_summary, test_start=config.test_start)
            archive_path = prepare_station_archive(config.raw_dir)
            with closing(iter_station_rows(archive_path)) as rows:
                result = analyze_development(rows, frame, quality, exploration, config)
            print(f"Development: {result['development_rows']} source rows, {len(result['station_pairs'])} station pairs.")
            print_development_profile(result)
            output = config.analysis_dir / "development_diagnostics.json"
            write_evaluation(output, result)
            print(f"Analysis written to {output}")
        elif args.command == "analyze-components":
            features, frame = read_development(config)
            result = analyze_components(frame, config)
            output = config.analysis_dir / COMPONENTS_FILE
            write_evaluation(output, result)
            print(*component_lines(result), sep="\n")
            print(f"Analysis written to {output}")
        elif args.command == "audit-preprocessing":
            features, frame = read_development(config)
            preprocessing = audit_preprocessing(
                frame, features, validation_starts=config.validation_starts, test_start=config.test_start
            )
            write_preprocessing(config.preprocessing_summary, preprocessing)
            print_preprocessing(preprocessing)
            print(f"Preprocessing audit written to {config.preprocessing_summary}")
        elif args.command in ("evaluate-ridge", "evaluate-forest", "evaluate-boosting"):
            features, frame = read_development(config)
            if args.command == "evaluate-ridge":
                print(f"Ridge alpha: {config.ridge_alpha:g} for both configurations", flush=True)
                validation_summary: ValidationSummary = evaluate_ridge(
                    frame, features, alpha=config.ridge_alpha,
                    validation_starts=config.validation_starts, test_start=config.test_start,
                )
                output = config.ridge_summary
            elif args.command == "evaluate-forest":
                print(
                    f"Random forest: {config.forest.n_estimators} trees, "
                    f"{config.forest.max_features:.0%} of the inputs tried at each split, "
                    f"at least {config.forest.min_samples_leaf} rows per leaf, seed {config.forest.random_state}",
                    flush=True,
                )
                validation_summary = evaluate_forest(
                    frame, features, config=config.forest,
                    validation_starts=config.validation_starts, test_start=config.test_start,
                )
                output = config.forest_summary
            else:
                print(
                    f"Histogram gradient boosting: {config.boosting.max_iter} rounds, "
                    f"learning rate {config.boosting.learning_rate:g}, "
                    f"up to {config.boosting.max_leaf_nodes} leaves per tree, "
                    f"seed {config.boosting.random_state}",
                    flush=True,
                )
                validation_summary = evaluate_boosting(
                    frame, features, config=config.boosting,
                    validation_starts=config.validation_starts, test_start=config.test_start,
                )
                output = config.boosting_summary
            write_evaluation(output, validation_summary)
            print_validation(validation_summary)
            print(f"Validation summary written to {output}")
        elif args.command == "evaluate-knn":
            features, frame = read_development(config)
            print(f"k-nearest neighbours: k={config.knn.n_neighbors}, inverse distance weights", flush=True)
            summary = evaluate_knn(
                frame, features, config=config.knn,
                validation_starts=config.validation_starts, test_start=config.test_start,
            )
            write_evaluation(config.knn_summary, summary)
            print_validation(summary)
            print(*neighbor_lines(summary), sep="\n")
            print(f"Validation summary written to {config.knn_summary}")
        elif args.command == "evaluate-logistic":
            features, frame = read_development(config)
            result = evaluate_logistic(
                frame, features, validation_starts=config.validation_starts, test_start=config.test_start,
            )
            output = config.analysis_dir / LOGISTIC_FILE
            write_evaluation(output, result)
            print(*logistic_lines(result), sep="\n")
            print(f"Validation summary written to {output}")
        elif args.command == "select-alert-levels":
            features, frame = read_development(config)
            result = select_alert_levels(frame, features, config)
            output = config.analysis_dir / LEVELS_FILE
            write_evaluation(output, result)
            print(*level_lines(result, LABELS), sep="\n")
            print(f"Alert levels written to {output}")
        elif args.command == "analyze-validation":
            features, frame = read_development(config)
            ridge, forest, boosting, knn = read_model_validation(config)
            result = analyze_validation(frame, features, config, ridge, forest, boosting, knn)
            print(f"Matched validation rows per configuration: {result['validation_rows']}.")
            for model, bounds in result["nonnegative_predictions"].items():
                print(
                    f"{model}: changed {bounds['changed']} predictions; "
                    f"MAE {bounds['before']['mae']:.4f} -> {bounds['after']['mae']:.4f}; "
                    f"RMSE {bounds['before']['rmse']:.4f} -> {bounds['after']['rmse']:.4f} ug/m3"
                )
            output = config.analysis_dir / "validation_sensitivity.json"
            write_evaluation(output, result)
            print(f"Analysis written to {output}")
        elif args.command == "analyze-importance":
            features, frame = read_development(config)
            ridge, forest, boosting, knn = read_model_validation(config)
            result = analyze_importance(
                frame, features, config, {"ridge": ridge, "forest": forest, "boosting": boosting, "knn": knn},
            )
            output = config.analysis_dir / IMPORTANCE_FILE
            write_evaluation(output, result)
            print(*importance_lines(result), sep="\n")
            print(f"Analysis written to {output}")
        elif args.command == "tune-models":
            features, frame = read_development(config)
            ridge, _, boosting, _ = read_model_validation(config)
            result = search_settings(frame, features, config, ridge, boosting)
            output = config.analysis_dir / "hyperparameter_search.json"
            write_evaluation(output, result)
            for scope in ("local", "network"):
                best = min(result["boosting"], key=lambda item: item[scope]["validation_mae"])
                print(
                    f"Boosting {scope}: best validation MAE {best[scope]['validation_mae']:.4f} with "
                    f"learning rate {best['learning_rate']:g}, {best['max_leaf_nodes']} leaves, {best['max_iter']} rounds."
                )
            print(f"Search written to {output}")
        elif args.command in ("evaluate-test", "estimate-uncertainty", "diagnose-test"):
            read_model_validation(config)
            previous = read_holdout(config) if args.command != "evaluate-test" else None
            targets = read_targets(
                config.target_summary, horizon_hours=config.horizon_hours, test_start=config.test_start,
            )
            features, development = read_development(config)
            archive_path = prepare_station_archive(config.raw_dir)
            with closing(iter_station_rows(archive_path)) as rows:
                test = build_holdout_features(rows, targets, features, config)
            evaluation = evaluate_holdout(development, test, features, targets, config)
            if previous is None:
                write_evaluation(config.holdout_summary, evaluation.summary)
                print_holdout(evaluation.summary)
                print(f"Final-test summary written to {config.holdout_summary}")
            elif args.command == "estimate-uncertainty":
                uncertainty = estimate_uncertainty(evaluation, previous, config.bootstrap)
                write_evaluation(config.uncertainty_summary, uncertainty)
                print_uncertainty(uncertainty)
                print(f"Uncertainty summary written to {config.uncertainty_summary}")
            else:
                diagnoses = analyze_holdout(development, evaluation, previous)
                write_holdout_diagnostics(config.analysis_dir, evaluation, diagnoses)
                print(*diagnosis_lines(diagnoses), sep="\n")
                print(*missing_target_lines(diagnoses), sep="\n")
                print(*station_change_lines(diagnoses), sep="\n")
                print(*band_change_lines(diagnoses), sep="\n")
                print(f"Predictions and diagnostics written to {config.analysis_dir}")
        elif args.command == "diagnose-residuals":
            holdout = read_holdout(config)
            predictions = config.analysis_dir / "holdout_predictions.csv.gz"
            result = diagnose_residuals(predictions, holdout)
            output = config.analysis_dir / "residual_diagnostics.json"
            write_evaluation(output, result)
            for model, details in result["models"].items():
                print(f"{model}: residual mean {details['summary']['mean']:.3f}, sd {details['summary']['sd']:.3f}.")
            print(*residual_autocorrelation_lines(result), sep="\n")
            print(f"Residual diagnostics written to {output}")
        elif args.command == "diagnose-alerts":
            holdout = read_holdout(config)
            diagnostics = json.loads((config.analysis_dir / "holdout_diagnostics.json").read_text(encoding="utf-8"))
            result = analyze_alerts(config.analysis_dir / "holdout_predictions.csv.gz", diagnostics, holdout, config)
            output = config.analysis_dir / ALERTS_FILE
            write_evaluation(output, result)
            print(*alert_lines(result), sep="\n")
            print(*sweep_lines(result), sep="\n")
            print(f"Alert diagnostics written to {output}")
        elif args.command == "build-report":
            from pm25.report import build_report

            path = build_report(config, *read_results(config), edition=args.edition)
            print(f"Report written to {path}")
    except (OSError, BadZipFile, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"{args.command} failed. {error}\n")


if __name__ == "__main__":
    main()
