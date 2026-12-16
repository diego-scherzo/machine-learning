"""Lines of command output shared by the terminal commands and the report evidence blocks."""

from pm25.exploration import ExplorationSummary
from pm25.features import FeatureSummary
from pm25.targets import TargetSummary

STRONG_CORRELATION = 0.7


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


def feature_headline(summary: FeatureSummary) -> list[str]:
    """Count the shared development rows and the features of the two configurations."""
    return [
        f"Shared development rows: {summary['rows']} ({summary['observed_targets']} with a measured target)",
        f"Features: {len(summary['local_columns'])} local, {len(summary['network_columns'])} with other stations",
    ]


def profile_sections(result: dict) -> dict[str, list[str]]:
    """Format each check of the development profile that analyze-data prints."""
    cardinality = ["Distinct values (missing excluded)"]
    cardinality += [f"  {name:<14} {summary['distinct']:>7}" for name, summary in result["numeric"].items()]
    cardinality += [f"  {name:<14} {count:>7}" for name, count in result["categorical_distinct"].items()]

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

    stations = [f"{'Station':<16} {'Values':>7} {'Q1':>7} {'Median':>7} {'Q3':>7}"]
    stations += [
        f"{box['label']:<16} {box['n']:>7} {box['q1']:>7.1f} {box['med']:>7.1f} {box['q3']:>7.1f}"
        for box in result["station_boxes"]
    ]
    wind = [f"{'Wind direction':<16} {'Rows':>7}"]
    wind += [f"{'(missing)' if name == '(missing)' else name:<16} {count:>7}" for name, count in result["wind_counts"].items()]
    pairs_line = [
        f"Complete cases for the two density panels (PM2.5 at issuance and other-station median): "
        f"{result['bivariate']['pm25_lag_0h']['count']}"
    ]
    return {
        "bivariate": pairs_line, "cardinality": cardinality, "autocorrelation": autocorrelation, "correlations": correlations,
        "extremes": extreme_lines, "stations": stations, "wind": wind,
    }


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
