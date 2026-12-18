"""Format the terminal summaries of the analysis steps, in pipeline order.

The command line prints these lines and the reports embed the same ones, so both show identical figures.
"""

from pathlib import Path

from pm25.components import INPUT_COMPONENTS
from pm25.baselines import BaselineSummary
from pm25.quality_report import format_categorical_report, format_consistency, format_numeric_report
from pm25.data_checks import (
    DataSummary, format_development_missing, format_first_row, format_missing_columns, format_missing_runs,
    format_overview, format_split, format_station_hours,
)
from pm25.exploration import ExplorationSummary
from pm25.features import FeatureSummary
from pm25.holdout import HoldoutSummary
from pm25.preprocessing import PreprocessingSummary
from pm25.targets import TargetSummary
from pm25.uncertainty import UncertaintySummary
from pm25.validation import MODEL_FAMILIES, ValidationSummary

FAMILY_NAMES = {"ridge": "Ridge", "forest": "Forest", "boosting": "Boosting", "knn": "k-NN"}

STRONG_CORRELATION = 0.7


def console_block(label: str, lines: list[str]) -> str:
    """Wrap terminal output in a fenced block with a caption naming the command that prints it."""
    return "\n".join((f"```text {label}", *lines, "```"))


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

    print()
    print(*format_split(summary), sep="\n")
    print("Both periods contain observations, have no overlap, and account for all rows.")

    missing = summary["development_pm25_missing"]
    print()
    quality = summary["development_quality"]
    print("Data quality report of the development rows")
    for show in (format_numeric_report, format_categorical_report, format_consistency):
        print(*show(quality), sep="\n")
        print()
    print(*format_development_missing(summary), sep="\n")
    for label, groups in (("Station", missing["by_station"]), ("Month", missing["by_month"])):
        print(f"\n{label:<16} {'Rows':>7} {'Missing':>8} {'Share':>8}")
        for group, counts in groups.items():
            print(f"{group:<16} {counts['row_count']:>7} {counts['missing_count']:>8} {counts['share']:>8.2%}")

    runs = summary["development_pm25_runs"]
    print()
    print(*format_missing_runs(summary)[:3 + len(runs["by_duration"])], sep="\n")
    print(f"\n{'Station':<16} {'Runs':>7} {'Hours':>8} {'Max (h)':>8}")
    for station, counts in runs["by_station"].items():
        longest = counts["longest"]
        max_hours = longest["hours"] if longest else 0
        print(f"{station:<16} {counts['runs']:>7} {counts['hours']:>8} {max_hours:>8}")
    if runs["longest"]:
        print(format_missing_runs(summary)[-1])


def exploration_headline(summary: ExplorationSummary) -> list[str]:
    """Describe the measured development PM2.5 and the month with the highest P90."""
    overall = summary["overall"]
    peak_month, peak = max(
        ((month, counts) for month, counts in summary["monthly"].items() if counts["observed"]),
        key=lambda item: item[1]["p90"],
    )
    return [
        f"Development PM2.5: {overall['observed']} measured values in {summary['development_rows']} rows",
        f"Median: {overall['median']:.1f} ug/m3, P90: {overall['p90']:.1f} ug/m3",
        f"Highest monthly P90: {peak_month}, {peak['p90']:.1f} ug/m3 (monthly median {peak['median']:.1f} ug/m3)",
    ]


def print_exploration(summary: ExplorationSummary) -> None:
    print(*exploration_headline(summary), sep="\n")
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


def target_lines(summary: TargetSummary) -> list[str]:
    """Count the aligned targets and the examples that cross the test cutoff."""
    development = summary["development"]
    lines = [
        f"Forecast horizon: {summary['horizon_hours']} hours",
        f"Development candidates: {development['candidates']}",
        f"  Observed targets: {development['available']}",
        f"  Missing measurement at target time: {development['missing_value']}",
        f"  No row at target time: {development['missing_row']}",
        f"Final test candidates by timestamp: {summary['test_candidates']}",
        f"  No row at target time: {summary['test_missing_rows']}",
        f"  Forecast origin before test cutoff: {summary['origins_crossing_cutoff']}",
        f"Forecast origins with target beyond the calendar: {summary['outside_calendar']}",
    ]
    if example := summary["boundary_example"]:
        lines.append(
            f"Cutoff example: {example['station']}, forecast {example['forecast_time']}, target {example['target_time']} (test)"
        )
    return lines


def print_target_summary(summary: TargetSummary) -> None:
    print(*target_lines(summary), sep="\n")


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


def feature_headline(summary: FeatureSummary) -> list[str]:
    """Count the shared development rows and the features of the two configurations."""
    return [
        f"Shared development rows: {summary['rows']} ({summary['observed_targets']} with a measured target)",
        f"Features: {len(summary['local_columns'])} local; with other stations they also receive "
        f"{len(summary['network_columns']) - len(summary['local_columns'])} station readings, reduced to {INPUT_COMPONENTS} components",
    ]


def print_feature_summary(summary: FeatureSummary) -> None:
    print(*feature_headline(summary), sep="\n")
    print(f"\n{'Feature':<24} {'Missing':>8} {'Share':>9}")
    for column, count in summary["missing_by_column"].items():
        print(f"{column:<24} {count:>8} {count / summary['rows']:>9.2%}")
    print(f"\n{'Other stations available':<25} {'Rows':>8}")
    for count, rows in summary["other_station_count_distribution"].items():
        print(f"{count:<25} {rows:>8}")


def mean_station_correlation(pairs: list[dict], station: str) -> float:
    """Average the Pearson correlations between one station and each of the others."""
    values = [pair["pearson_r"] for pair in pairs if station in (pair["station_a"], pair["station_b"])]
    return sum(values) / len(values)


MONTH_LABELS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def share_lines(shares: list[tuple[str, float]], per_line: int, width: int) -> list[str]:
    """Lay out labelled percentages in a fixed number of columns."""
    cells = [f"{label:<{width}}{share:>6.1%}" for label, share in shares]
    return ["  " + "   ".join(cells[start:start + per_line]) for start in range(0, len(cells), per_line)]


def target_balance_lines(balance: dict) -> list[str]:
    hours = balance["by_hour"]
    low, high = min(hours, key=hours.get), max(hours, key=hours.get)
    below, above, episodes = balance["below_at_issuance"], balance["above_at_issuance"], balance["episodes"]
    events = below["events"] + above["events"]
    return [
        f"Event: PM2.5 6 h ahead >= {balance['threshold']:g} (development P90)",
        f"Events: {balance['events']} of {balance['cases']} ({balance['share']:.1%}); "
        f"always answering 'no' is right {1 - balance['share']:.1%}",
        f"Target mean {balance['mean']:.1f}, median {balance['median']:.1f}, skewness {balance['skewness']:.2f} "
        f"(log {balance['log_skewness']:.2f})",
        "Event share by month of the target:",
        *share_lines([(MONTH_LABELS[int(month) - 1], share) for month, share in balance["by_month"].items()], 6, 4),
        "Event share by station:",
        *share_lines(list(balance["by_station"].items()), 3, 14),
        f"Event share by hour of the target: from {hours[low]:.1%} at {int(low):02d}:00 "
        f"to {hours[high]:.1%} at {int(high):02d}:00",
        "Chance of an event, by PM2.5 at issuance:",
        f"  below the threshold {below['share']:.1%}, at or above it {above['share']:.1%}",
        f"Events starting below the threshold: {below['events']} of {events} ({below['events'] / events:.1%}),",
        "  counting those with a measurement at issuance",
        f"Episodes at or above the threshold: {episodes['count']}, median {episodes['median_hours']:g} h",
        f"  {episodes['share_6h']:.1%} lasting 6 h or more, longest {episodes['longest']} h",
    ]


def condition_lines(conditions: dict) -> list[str]:
    rain = conditions["rain"]
    return [
        "Share of events 6 h later, by weather at issuance",
        "Wind speed (m/s):",
        *share_lines([(item["band"], item["share"]) for item in conditions["wind_speed"]], 5, 7),
        "Wind direction:",
        *share_lines(list(conditions["wind_direction"].items()), 6, 4),
        f"Rain: {rain['wet']:.1%} with rain, {rain['dry']:.1%} without",
    ]


def profile_sections(result: dict) -> dict[str, list[str]]:
    """Format each check of the development profile that analyze-data prints."""
    acf = result["autocorrelation"]
    autocorrelation = [f"PM2.5 autocorrelation, mean of {len(acf['by_station'])} stations (min-max)"]
    for lag in (1, 6, 12, 23, 24, 25, 48):
        values = [series[lag] for series in acf["by_station"].values()]
        autocorrelation.append(f"  lag {lag:>2} h   {acf['mean'][lag]:.3f}  ({min(values):.3f}-{max(values):.3f})")

    correlation = result["feature_correlation"]
    columns, matrix = correlation["columns"], correlation["matrix"]
    pairs = sorted(
        ((abs(matrix[i][j]), columns[i], columns[j], matrix[i][j]) for i in range(len(columns)) for j in range(i)),
        reverse=True,
    )
    strong = [pair for pair in pairs if pair[0] >= STRONG_CORRELATION]
    correlations = [
        f"Feature correlations on {correlation['rows']} examples: {len(strong)} of {len(pairs)} pairs with |r| >= 0.7"
    ]
    correlations += [f"  {first} ~ {second}  r = {value:+.3f}" for _, first, second, value in strong]

    extremes = result["extremes"]
    top = extremes["maximum"]
    extreme_lines = []
    for key, label in (("above_fence", f"above the IQR fence ({extremes['fence']:g})"),
                       ("above_limit", f"at least {extremes['limit']:g}")):
        counts = extremes[key]
        extreme_lines.append(
            f"PM2.5 {label}: {counts['cases']} values, {counts['supported']} with the previous hour "
            "or the other stations also above the fence"
        )
    extreme_lines.append(
        f"Maximum PM2.5: {top['value']:g} at {top['station']} on {top['time']}; "
        f"previous hour {top['previous_hour']}, other stations median {top['other_stations_median']}"
    )
    extreme_lines.append(
        "Impossible values: " + ", ".join(f"{name} {count}" for name, count in extremes["impossible"].items())
    )

    stations = [f"{'Station':<16} {'Values':>7} {'Q1':>7} {'Median':>7} {'Q3':>7} {'Mean r':>7}"]
    stations += [
        f"{box['label']:<16} {box['n']:>7} {box['q1']:>7.1f} {box['med']:>7.1f} {box['q3']:>7.1f} "
        f"{mean_station_correlation(result['station_pairs'], box['label']):>7.3f}"
        for box in result["station_boxes"]
    ]
    wind = [f"{'Wind direction':<16} {'Rows':>7}"]
    wind += [f"{'(missing)' if name == '(missing)' else name:<16} {count:>7}" for name, count in result["wind_counts"].items()]
    pairs_line = [
        f"Complete cases for the two density panels (PM2.5 at issuance and first component): "
        f"{result['bivariate']['pm25_lag_0h']['count']}"
    ]
    return {
        "target": target_balance_lines(result["target_balance"]), "conditions": condition_lines(result["conditions"]),
        "bivariate": pairs_line, "autocorrelation": autocorrelation, "correlations": correlations,
        "extremes": extreme_lines, "stations": stations, "wind": wind,
    }


def print_development_profile(result: dict) -> None:
    """Print the checks of the development data profile."""
    for lines in profile_sections(result).values():
        print(*lines, sep="\n")
        print()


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
        low, high = fold["component_variance"]
        print(f"  Variance of the other stations kept by their components: {low:.1%} to {high:.1%}")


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


def holdout_count_lines(summary: dict) -> list[str]:
    """State how many test candidates have an observed target and a persistence forecast."""
    return [
        f"Test: {summary['candidates']} candidates; {summary['observed_targets']} observed targets; "
        f"{summary['missing_target_values']} missing readings and {summary['missing_target_rows']} missing rows",
        f"Cases shared with persistence: {summary['common_rows']}",
    ]


def print_holdout(summary: HoldoutSummary) -> None:
    print(f"Final test target times: {summary['first_target']} to {summary['last_target']}")
    print(
        f"First test forecast: {summary['first_forecast']}; last training target: {summary['last_training_target']}"
    )
    print(f"Training: {summary['training_rows']} rows; observed labels held back: {summary['embargoed_targets']}")
    print(*holdout_count_lines(summary), sep="\n")
    for label in MODEL_FAMILIES:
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


def diagnosis_lines(diagnostics: dict) -> list[str]:
    """Count the scored test cases and the negative predictions of each model."""
    return [
        f"Scored {diagnostics['observed_targets']} targets and {diagnostics['common_rows']} common cases.",
        *[f"{model}: {scores['negative']} negative predictions among scored targets."
          for model, scores in diagnostics["overall"].items()],
    ]


def missing_target_lines(diagnostics: dict) -> list[str]:
    """Describe the hours of the missing test targets through the other stations."""
    thresholds = diagnostics["thresholds"]
    groups = diagnostics["missing_targets"]
    lines = [
        "Other stations' median PM2.5 at the target hour (test, ug/m3)",
        f"{'Target':<9} {'Rows':>7} {'Context':>8} {'Median':>7} {'Mean':>7} {'P90':>7} "
        f"{'>=' + format(thresholds['p90'], '.0f'):>7} {'>=' + format(thresholds['p99'], '.0f'):>7}",
    ]
    for label in ("observed", "missing"):
        group = groups[label]
        lines.append(
            f"{label:<9} {group['rows']:>7} {group['with_context']:>8} {group['median']:>7.1f} "
            f"{group['mean']:>7.1f} {group['p90']:>7.1f} {group['share_from_p90']:>7.1%} "
            f"{group['share_from_p99']:>7.1%}"
        )
    return lines


def station_change_lines(diagnostics: dict) -> list[str]:
    """Compare local and network errors and mean residuals station by station."""
    lines = ["Test by station: MAE change (dMAE) and mean residual, local (bL) and with other stations (bN)"]
    # Two families per table keep the lines within the width of the printed panels.
    for first, second in (("ridge", "forest"), ("boosting", "knn")):
        titles = [f"------ {FAMILY_NAMES[family]} ------" for family in (first, second)]
        lines += [
            f"{'':<14}{titles[0]:>21}{titles[1]:>21}",
            f"{'Station':<14}" + f"{'dMAE':>7}{'bL':>7}{'bN':>7}" * 2,
        ]
        for group in diagnostics["groups"]["station"]:
            values = f"{group['group']:<14}"
            for family in (first, second):
                local, network = (group["metrics"][f"{family}_{scope}"] for scope in ("local", "network"))
                values += f"{network['mae'] - local['mae']:>+7.2f}{local['bias']:>+7.2f}{network['bias']:>+7.2f}"
            lines.append(values)
    return lines


def band_change_lines(diagnostics: dict) -> list[str]:
    """Show absolute and relative MAE changes and mean residuals by observed concentration band."""
    lines = [
        "Test by observed PM2.5 band (bias = prediction - observation)",
        f"{'Band':<12} {'Cases':>6} {'Model':<8} {'MAE loc':>8} {'MAE net':>8} {'dMAE':>6} {'dMAE%':>6} "
        f"{'bias loc':>9} {'bias net':>9}",
    ]
    for group in diagnostics["groups"]["band"]:
        for family in MODEL_FAMILIES:
            local, network = (group["metrics"][f"{family}_{scope}"] for scope in ("local", "network"))
            change = network["mae"] - local["mae"]
            lines.append(
                f"{group['group']:<12} {group['n']:>6} {family:<8} {local['mae']:>8.2f} {network['mae']:>8.2f} "
                f"{change:>+6.2f} {change / local['mae']:>+6.1%} {local['bias']:>+9.2f} {network['bias']:>+9.2f}"
            )
    return lines


def residual_autocorrelation_lines(residuals: dict) -> list[str]:
    """List the residual autocorrelation of the network models at selected lags."""
    models = residuals["models"]
    lines = [
        "Residual autocorrelation on the test, mean of the stations (network models)",
        f"{'Lag':<6} {'Ridge':>7} {'Forest':>7} {'Boosting':>9} {'k-NN':>7}",
    ]
    for lag in (1, 2, 3, 5, 6, 7, 12, 24, 48):
        ridge, forest, boosting, knn = (
            models[f"{family}_network"]["autocorrelation"]["mean"][lag] for family in MODEL_FAMILIES
        )
        lines.append(f"{str(lag) + ' h':<6} {ridge:>7.3f} {forest:>7.3f} {boosting:>9.3f} {knn:>7.3f}")
    return lines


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
        for model in MODEL_FAMILIES:
            interval = result[model]
            estimate = summary["mae_changes"][model]
            print(f"    {model}: {estimate:+.2f} [{interval['lower']:+.2f}, {interval['upper']:+.2f}]")
