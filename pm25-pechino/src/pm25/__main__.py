"""Command-line interface for the PM2.5 forecasting project."""

import argparse
from contextlib import closing
from datetime import datetime
from importlib.metadata import version
from pathlib import Path
from zipfile import BadZipFile

from pandas import DataFrame

from pm25.analysis import analyze_development, analyze_holdout, write_holdout_diagnostics
from pm25.baselines import BaselineSummary, evaluate_persistence, read_baseline, write_baseline
from pm25.boosting import BoostingSummary, evaluate_boosting, read_boosting
from pm25.config import ProjectConfig, load_config
from pm25.data import (
    STATION_ARCHIVE_SHA256,
    STATION_CALENDAR_END,
    STATION_CALENDAR_START,
    iter_station_rows,
    prepare_station_archive,
)
from pm25.data_checks import (
    DataSummary, format_first_row, format_missing_columns, format_overview, format_station_hours, read_summary, summarize_rows, write_summary,
)
from pm25.exploration import ExplorationSummary, explore_pm25, read_exploration, write_exploration
from pm25.features import FeatureSummary, read_features, write_features
from pm25.holdout import HoldoutSummary, build_holdout_features, evaluate_holdout, read_holdout
from pm25.preprocessing import (
    PreprocessingSummary, audit_preprocessing, load_development_features, read_preprocessing, write_preprocessing,
)
from pm25.ridge import RidgeSummary, evaluate_ridge, read_ridge
from pm25.residuals import diagnose_residuals
from pm25.sensitivity import analyze_validation
from pm25.tuning import search_settings
from pm25.targets import TargetSummary, iter_development_targets, read_targets, write_targets
from pm25.uncertainty import UncertaintySummary, estimate_uncertainty
from pm25.validation import ValidationSummary, write_evaluation


def print_data_summary(archive_path: Path, summary: DataSummary) -> None:
    first_row = summary["first_row"]
    print(f"{'Verified station archive':<25} {archive_path}")
    print(*format_overview(summary), sep="\n")
    print("\nColumns and first row from the first station file in alphabetical order")
    print(*format_first_row(first_row), sep="\n")

    print(f"\nStation-hour checks ({summary['station_count']} stations)")
    print(f"Expected calendar: {summary['calendar_start']} to {summary['calendar_end']}")
    print(*format_station_hours(summary), sep="\n")
    for station, counts in summary["hours_by_station"].items():
        for timestamp, count in counts["duplicate_examples"].items():
            print(f"Duplicate: {station}, {timestamp} ({count} rows)")
        for timestamp in counts["missing_examples"]:
            print(f"Missing hour: {station}, {timestamp}")

    print("\nMissing values by column (UCI marker NA or empty field)")
    print(*format_missing_columns(summary), sep="\n")

    split = summary["observation_split"]
    print(f"\nChronological split of observations (test starts at midnight on {split['test_start']})")
    print(f"{'Period':<16} {'Rows':>7}  {'First hour':<16}  Last hour")
    for label, period in (("Development", split["development"]), ("Final test", split["test"])):
        first_hour = datetime.fromisoformat(period["start"])
        last_hour = datetime.fromisoformat(period["end"])
        print(
            f"{label:<16} {period['row_count']:>7}  "
            f"{first_hour:%Y-%m-%d %H:%M}  {last_hour:%Y-%m-%d %H:%M}"
        )
    print("Both periods contain observations, have no overlap, and account for all rows.")

    missing = summary["development_pm25_missing"]
    overall = missing["overall"]
    print(
        f"\nPM2.5 missing in development: {overall['missing_count']} of "
        f"{overall['row_count']} rows ({overall['share']:.2%})"
    )
    for label, groups in (("Station", missing["by_station"]), ("Month", missing["by_month"])):
        print(f"\n{label:<16} {'Rows':>7} {'Missing':>8} {'Share':>8}")
        for group, counts in groups.items():
            print(f"{group:<16} {counts['row_count']:>7} {counts['missing_count']:>8} {counts['share']:>8.2%}")

    runs = summary["development_pm25_runs"]
    print(f"\nPM2.5 missing-hour runs in development: {runs['runs']} runs, {runs['hours']} hours")
    print(f"{'Duration (h)':<16} {'Runs':>7} {'Hours':>8}")
    for duration, counts in runs["by_duration"].items():
        print(f"{duration:<16} {counts['runs']:>7} {counts['hours']:>8}")
    print(f"\n{'Station':<16} {'Runs':>7} {'Hours':>8} {'Max (h)':>8}")
    for station, counts in runs["by_station"].items():
        longest = counts["longest"]
        max_hours = longest["hours"] if longest else 0
        print(f"{station:<16} {counts['runs']:>7} {counts['hours']:>8} {max_hours:>8}")
    if longest := runs["longest"]:
        print(
            f"Longest run: {longest['station']}, {longest['hours']} hours, "
            f"{longest['start']} through {longest['end']} (inclusive)"
        )


def print_exploration(summary: ExplorationSummary) -> None:
    overall = summary["overall"]
    print(f"Development PM2.5: {overall['observed']} measured values in {summary['development_rows']} rows")
    print(f"Median: {overall['median']:.1f} ug/m3, P90: {overall['p90']:.1f} ug/m3")
    print(f"\n{'Month':<10} {'Observed':>8} {'Median':>8} {'P90':>8}")
    for month, counts in summary["monthly"].items():
        if counts["observed"]:
            print(f"{month:<10} {counts['observed']:>8} {counts['median']:>8.1f} {counts['p90']:>8.1f}")
        else:
            print(f"{month:<10} {0:>8} {'--':>8} {'--':>8}")

    print(f"\n{'Station A':<16} {'Station B':<16} {'Paired hours':>12} {'Pearson r':>9}")
    for pair in summary["station_pairs"]:
        r = pair["pearson_r"]
        coefficient = f"{r:.3f}" if r is not None else "--"
        print(
            f"{pair['station_a']:<16} {pair['station_b']:<16} "
            f"{pair['paired_hours']:>12} {coefficient:>9}"
        )


def print_target_summary(summary: TargetSummary) -> None:
    development = summary["development"]
    print(f"Forecast horizon: {summary['horizon_hours']} hours")
    print(f"Development candidates: {development['candidates']}")
    print(f"  Observed targets: {development['available']}")
    print(f"  Missing measurement at target time: {development['missing_value']}")
    print(f"  No row at target time: {development['missing_row']}")
    print(f"Final test candidates by timestamp: {summary['test_candidates']}")
    print(f"  No row at target time: {summary['test_missing_rows']}")
    print(f"  Forecast origin before test cutoff: {summary['origins_crossing_cutoff']}")
    print(f"Forecast origins with target beyond the calendar: {summary['outside_calendar']}")
    if example := summary["boundary_example"]:
        print(f"Cutoff example: {example['station']}, forecast {example['forecast_time']}, target {example['target_time']} (test)")


def print_baseline(summary: BaselineSummary) -> None:
    print("Persistence validation (target dates, exclusive end)")
    print(f"{'Start':<10} {'End':<10} {'Observed':>8} {'Scored':>8} {'Coverage':>9} {'MAE':>8} {'RMSE':>8}")
    for block in summary["blocks"]:
        coverage = f"{block['coverage']:.2%}" if block["coverage"] is not None else "--"
        mae = f"{block['mae']:.2f}" if block["mae"] is not None else "--"
        rmse = f"{block['rmse']:.2f}" if block["rmse"] is not None else "--"
        print(
            f"{block['start']:<10} {block['end_exclusive']:<10} {block['observed_targets']:>8} "
            f"{block['scored']:>8} {coverage:>9} {mae:>8} {rmse:>8}"
        )
    overall = summary["overall"]
    print(f"Overall MAE: {overall['mae']:.2f} ug/m3, RMSE: {overall['rmse']:.2f} ug/m3")
    print(
        f"Scored {overall['scored']} of {overall['observed_targets']} observed targets "
        f"({overall['coverage']:.2%}); {overall['missing_at_origin']} had no measurement at issuance."
    )


def print_feature_summary(summary: FeatureSummary) -> None:
    print(f"Shared development rows: {summary['rows']} ({summary['observed_targets']} with a measured target)")
    print(f"Features: {len(summary['local_columns'])} local, {len(summary['network_columns'])} with other stations")
    print(f"\n{'Feature':<24} {'Missing':>8} {'Share':>9}")
    for column, count in summary["missing_by_column"].items():
        print(f"{column:<24} {count:>8} {count / summary['rows']:>9.2%}")
    print(f"\n{'Other stations available':<25} {'Rows':>8}")
    for count, rows in summary["other_station_count_distribution"].items():
        print(f"{count:<25} {rows:>8}")


def print_preprocessing(summary: PreprocessingSummary) -> None:
    for fold in summary["folds"]:
        print(f"\nValidation targets: {fold['start']} to {fold['end_exclusive']} (exclusive)")
        print(
            f"Training: {fold['training_rows']} rows through target {fold['last_training_target']}; "
            f"validation: {fold['validation_rows']} rows, first forecast {fold['first_validation_forecast']}"
        )
        print(f"Observed targets held back before this block: {fold['embargoed_targets']}")
        for label in ("local", "network"):
            result = fold[label]
            print(
                f"  {label}: {result['features_out']} transformed columns; missing cells before / "
                f"non-finite cells after: train {result['training_missing_before']} / {result['training_nonfinite_after']}, "
                f"validation {result['validation_missing_before']} / {result['validation_nonfinite_after']}"
            )
            print(
                f"    Training median PM2.5 at issuance: {result['training_pm25_median']:.1f} ug/m3; "
                f"validation rows with unseen wind categories: {result['unseen_wind_rows']}"
            )


def print_validation(summary: ValidationSummary) -> None:
    for fold in summary["folds"]:
        print(f"\nValidation targets: {fold['start']} to {fold['end_exclusive']} (exclusive)")
        print(
            f"  Training: {fold['training_rows']} rows; validation: {fold['validation_rows']} rows "
            f"({fold['common_rows']} shared with persistence)"
        )
        print(
            f"  Validation MAE local: {fold['local']['mae']:.2f}; with other stations: {fold['network']['mae']:.2f}; "
            f"change (with other stations minus local): {fold['mae_change']:+.2f} ug/m3"
        )
        if training := fold.get("training_mae"):
            print(f"  Training MAE local: {training['local']:.2f}; with other stations: {training['network']:.2f} ug/m3")
    if training := summary.get("training_mae"):
        training_rows = sum(fold["training_rows"] for fold in summary["folds"])
        print(f"\nPooled training MAE across {training_rows} row uses (overlapping windows, ug/m3)")
        print(f"  Local: {training['local']:.2f}; with other stations: {training['network']:.2f}")
    validation_rows = sum(fold["validation_rows"] for fold in summary["folds"])
    print(f"\nAll {validation_rows} validation rows (ug/m3)")
    for label in ("local", "network"):
        scores = summary["overall"][label]
        print(f"  {label}: MAE {scores['mae']:.2f}, RMSE {scores['rmse']:.2f}")
    common = summary["common_with_persistence"]
    print(f"\nCommon comparison on {common['rows']} rows (ug/m3)")
    for label in ("persistence", "local", "network"):
        scores = common[label]
        print(f"  {label}: MAE {scores['mae']:.2f}, RMSE {scores['rmse']:.2f}")


def print_holdout(summary: HoldoutSummary) -> None:
    print(f"Final test target times: {summary['first_target']} to {summary['last_target']}")
    print(
        f"First test forecast: {summary['first_forecast']}; last training target: {summary['last_training_target']}"
    )
    print(f"Training: {summary['training_rows']} rows; observed labels held back: {summary['embargoed_targets']}")
    print(
        f"Test: {summary['candidates']} candidates; {summary['observed_targets']} observed targets; "
        f"{summary['missing_target_values']} missing readings and {summary['missing_target_rows']} missing rows"
    )
    print(f"Cases shared with persistence: {summary['common_rows']}")
    for label in ("ridge", "boosting"):
        scores = summary[label]
        for sample in ("overall", "common"):
            comparison = scores[sample]
            local = comparison["local"]
            network = comparison["network"]
            print(f"  {label} ({sample}, ug/m3)")
            print(f"    Local: MAE {local['mae']:.2f}, RMSE {local['rmse']:.2f}")
            print(f"    With other stations: MAE {network['mae']:.2f}, RMSE {network['rmse']:.2f}")
            print(f"    MAE change: {comparison['mae_change']:+.2f}")
    baseline = summary["persistence"]
    print(f"  Persistence (common, ug/m3): MAE {baseline['mae']:.2f}, RMSE {baseline['rmse']:.2f}")


def read_model_validation(config: ProjectConfig) -> tuple[RidgeSummary, BoostingSummary]:
    ridge = read_ridge(
        config.ridge_summary, alpha=config.ridge_alpha, horizon_hours=config.horizon_hours,
        test_start=config.test_start, validation_starts=config.validation_starts, pm25_lags=config.pm25_lags,
    )
    boosting = read_boosting(
        config.boosting_summary, config=config.boosting, horizon_hours=config.horizon_hours,
        test_start=config.test_start, validation_starts=config.validation_starts, pm25_lags=config.pm25_lags,
    )
    return ridge, boosting


def read_development(config: ProjectConfig) -> tuple[FeatureSummary, DataFrame]:
    features = read_features(
        config.feature_summary, horizon_hours=config.horizon_hours,
        test_start=config.test_start, pm25_lags=config.pm25_lags,
    )
    return features, load_development_features(config.feature_summary, features)


def print_development_profile(result: dict) -> None:
    """Print the data-profile checks added to the development analysis."""
    print("Distinct values (missing excluded)")
    for name, summary in result["numeric"].items():
        print(f"  {name:<12} {summary['distinct']:>7}")
    for name, count in result["categorical_distinct"].items():
        print(f"  {name:<12} {count:>7}")
    acf = result["autocorrelation"]
    print(f"PM2.5 autocorrelation, mean of {len(acf['by_station'])} stations (min-max)")
    for lag in (1, 6, 12, 24, 48):
        values = [series[lag] for series in acf["by_station"].values()]
        print(f"  lag {lag:>2} h   {acf['mean'][lag]:.3f}  ({min(values):.3f}-{max(values):.3f})")
    correlation = result["feature_correlation"]
    columns, matrix = correlation["columns"], correlation["matrix"]
    pairs = sorted(
        ((abs(matrix[i][j]), columns[i], columns[j], matrix[i][j]) for i in range(len(columns)) for j in range(i)),
        reverse=True,
    )
    strong = [pair for pair in pairs if pair[0] >= 0.7]
    print(f"Feature correlations on {correlation['rows']} examples: {len(strong)} of {len(pairs)} pairs with |r| >= 0.7")
    for _, first, second, value in strong:
        print(f"  {first} ~ {second}  r = {value:+.3f}")
    extremes = result["extremes"]
    for key, label in (("above_fence", f"above the IQR fence ({extremes['fence']:g})"),
                       ("above_limit", f"at least {extremes['limit']:g}")):
        counts = extremes[key]
        print(f"PM2.5 {label}: {counts['cases']} values, {counts['supported']} with the previous hour or the other stations also above the fence")
    top = extremes["maximum"]
    print(f"Maximum PM2.5: {top['value']:g} at {top['station']} on {top['time']}; "
          f"previous hour {top['previous_hour']}, other stations median {top['other_stations_median']}")
    print("Impossible values: " + ", ".join(f"{name} {count}" for name, count in extremes["impossible"].items()))


def print_uncertainty(summary: UncertaintySummary) -> None:
    protocol = summary["bootstrap"]
    print(
        f"Paired cases: {summary['observed_targets']}; calendar days: {summary['calendar_days']}; "
        f"cases per day: {summary['min_daily_cases']} to {summary['max_daily_cases']}"
    )
    for model, correlation in summary["lag_one_correlations"].items():
        value = f"{correlation:+.2f}" if correlation is not None else "unavailable"
        print(f"  {model}: lag-one correlation of daily paired losses {value}")
    print(
        f"Approximate {protocol['confidence_level']:.0%} intervals using {protocol['replicates']} resamples "
        "per block length (change in MAE, ug/m3)"
    )
    for result in summary["intervals"]:
        days = result["block_days"]
        label = "primary" if days == protocol["block_days"] else "sensitivity"
        print(f"  {days}-day blocks ({label})")
        for model in ("ridge", "boosting"):
            interval = result[model]
            estimate = summary["mae_changes"][model]
            print(f"    {model}: {estimate:+.2f} [{interval['lower']:+.2f}, {interval['upper']:+.2f}]")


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
    subcommands.add_parser(
        "inspect-data",
        aliases=["controlla-dati"],
        help="Check the original station data and save the quality summary.",
    )
    report_parser = subcommands.add_parser("build-report", help="Build a report edition from saved results.")
    report_parser.add_argument("--edition", choices=("compact", "extended"), default="compact")
    subcommands.add_parser("explore-data", help="Explore PM2.5 measurements in the development period.")
    subcommands.add_parser("build-targets", help="Align development PM2.5 targets with the forecast horizon.")
    subcommands.add_parser("evaluate-persistence", help="Score persistence on the development validation blocks.")
    subcommands.add_parser("build-features", help="Build matched local and cross-station development inputs.")
    subcommands.add_parser("audit-preprocessing", help="Fit and verify Ridge preprocessing within each training block.")
    subcommands.add_parser("evaluate-ridge", help="Compare both Ridge configurations on development validation data.")
    subcommands.add_parser("evaluate-boosting", help="Compare both gradient boosting configurations on validation data.")
    subcommands.add_parser("evaluate-test", help="Evaluate the validated model configurations on the final chronological test.")
    subcommands.add_parser("estimate-uncertainty", help="Bootstrap paired final-test MAE changes in blocks of days.")
    subcommands.add_parser("analyze-data", help="Summarize development distributions and bivariate diagnostics.")
    subcommands.add_parser("diagnose-test", help="Reproduce fixed-model forecasts and diagnose final-test errors.")
    subcommands.add_parser("analyze-validation", help="Explore input groups and model settings on development folds.")
    subcommands.add_parser("tune-models", help="Search Ridge and boosting settings on the validation blocks only.")
    subcommands.add_parser("diagnose-residuals", help="Diagnose the residuals of the saved final-test forecasts.")
    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return

    try:
        config = load_config(args.config)
        if args.command == "build-report":
            from pm25.report import build_report

            summary = read_summary(config.quality_summary, test_start=config.test_start)
            exploration = read_exploration(config.exploration_summary, test_start=config.test_start)
            targets = read_targets(
                config.target_summary, horizon_hours=config.horizon_hours, test_start=config.test_start
            )
            baseline = read_baseline(
                config.persistence_summary, horizon_hours=config.horizon_hours,
                test_start=config.test_start, validation_starts=config.validation_starts,
            )
            features = read_features(
                config.feature_summary, horizon_hours=config.horizon_hours,
                test_start=config.test_start, pm25_lags=config.pm25_lags,
            )
            preprocessing = read_preprocessing(
                config.preprocessing_summary, horizon_hours=config.horizon_hours,
                test_start=config.test_start, validation_starts=config.validation_starts, pm25_lags=config.pm25_lags,
            )
            ridge, boosting = read_model_validation(config)
            holdout = read_holdout(config)
            path = build_report(
                config, summary, exploration, targets, baseline, features, preprocessing,
                ridge, boosting, holdout, edition=args.edition,
            )
            print(f"Report written to {path}")
        elif args.command in ("analyze-data", "analyze-validation"):
            features, frame = read_development(config)
            if args.command == "analyze-data":
                quality = read_summary(config.quality_summary, test_start=config.test_start)
                exploration = read_exploration(config.exploration_summary, test_start=config.test_start)
                archive_path = prepare_station_archive(config.raw_dir)
                with closing(iter_station_rows(archive_path)) as rows:
                    result = analyze_development(rows, frame, quality, exploration, config)
                output = config.analysis_dir / "development_diagnostics.json"
                print(f"Development: {result['development_rows']} source rows, {len(result['station_pairs'])} station pairs.")
                print_development_profile(result)
            else:
                ridge, boosting = read_model_validation(config)
                result = analyze_validation(frame, features, config, ridge, boosting)
                output = config.analysis_dir / "validation_sensitivity.json"
                print(f"Matched validation rows per configuration: {result['validation_rows']}.")
                for model, bounds in result["nonnegative_predictions"].items():
                    print(
                        f"{model}: changed {bounds['changed']} predictions; "
                        f"MAE {bounds['before']['mae']:.4f} -> {bounds['after']['mae']:.4f}; "
                        f"RMSE {bounds['before']['rmse']:.4f} -> {bounds['after']['rmse']:.4f} ug/m3"
                    )
            write_evaluation(output, result)
            print(f"Analysis written to {output}")
        elif args.command == "tune-models":
            features, frame = read_development(config)
            ridge, boosting = read_model_validation(config)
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
        elif args.command == "diagnose-residuals":
            holdout = read_holdout(config)
            predictions = config.analysis_dir / "holdout_predictions.csv.gz"
            result = diagnose_residuals(predictions, holdout)
            output = config.analysis_dir / "residual_diagnostics.json"
            write_evaluation(output, result)
            for model, details in result["models"].items():
                print(f"{model}: residual mean {details['summary']['mean']:.3f}, sd {details['summary']['sd']:.3f}.")
            print(f"Residual diagnostics written to {output}")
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
                print(f"Scored {diagnoses['observed_targets']} targets and {diagnoses['common_rows']} common cases.")
                for model, scores in diagnoses["overall"].items():
                    print(f"{model}: {scores['negative']} negative predictions among scored targets.")
                print(f"Predictions and diagnostics written to {config.analysis_dir}")
        elif args.command in ("evaluate-ridge", "evaluate-boosting"):
            features, frame = read_development(config)
            if args.command == "evaluate-ridge":
                print(f"Ridge alpha: {config.ridge_alpha:g} for both configurations", flush=True)
                validation_summary: ValidationSummary = evaluate_ridge(
                    frame, features, alpha=config.ridge_alpha,
                    validation_starts=config.validation_starts, test_start=config.test_start,
                )
                output = config.ridge_summary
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
        elif args.command == "audit-preprocessing":
            features, frame = read_development(config)
            preprocessing = audit_preprocessing(
                frame, features, validation_starts=config.validation_starts, test_start=config.test_start
            )
            write_preprocessing(config.preprocessing_summary, preprocessing)
            print_preprocessing(preprocessing)
            print(f"Preprocessing audit written to {config.preprocessing_summary}")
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
        elif args.command == "build-targets":
            archive_path = prepare_station_archive(config.raw_dir)
            with closing(iter_station_rows(archive_path)) as rows:
                targets = write_targets(
                    config.target_summary, rows, horizon_hours=config.horizon_hours, test_start=config.test_start
                )
            print_target_summary(targets)
            print(f"Target summary written to {config.target_summary}")
            print(f"Development examples written to {config.target_summary.with_suffix('.csv.gz')}")
        elif args.command == "explore-data":
            archive_path = prepare_station_archive(config.raw_dir)
            with closing(iter_station_rows(archive_path)) as rows:
                exploration = explore_pm25(rows, test_start=config.test_start)
            write_exploration(config.exploration_summary, exploration)
            print_exploration(exploration)
            print(f"Exploration summary written to {config.exploration_summary}")
        else:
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
    except (OSError, BadZipFile, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"{args.command} failed. {error}\n")


if __name__ == "__main__":
    main()
