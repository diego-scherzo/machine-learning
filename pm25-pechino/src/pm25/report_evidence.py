"""Show traceable extracts from the files produced by the analysis."""

import json
from csv import DictReader
from gzip import open as open_gzip
from pathlib import Path
from statistics import median, quantiles

from pm25.baselines import BaselineSummary
from pm25.config import ProjectConfig
from pm25.console_output import (
    band_change_lines, holdout_count_lines, mean_station_correlation, missing_target_lines, profile_sections,
    residual_autocorrelation_lines, station_change_lines,
)
from pm25.data import STATION_ARCHIVE_NAME
from pm25.data_checks import DataSummary, format_development_missing, format_first_row, format_missing_columns, format_missing_runs, format_overview, format_split, format_station_hours
from pm25.holdout import HoldoutSummary
from pm25.report_details import MODEL_NAMES, number, row
from pm25.uncertainty import read_uncertainty


def table(headings: tuple[str, ...], rows: list[tuple], *, right: bool = True) -> str:
    alignment = (":---", *("---:" if right else ":---" for _ in headings[1:]))
    return "\n".join((row(*headings), row(*alignment), *(row(*values) for values in rows)))


def console_block(label: str, lines: list[str]) -> str:
    """Wrap terminal output in a fenced block with a caption naming the command that prints it."""
    return "\n".join((f"```text {label}", *lines, "```"))


def missing_target_evidence(config: ProjectConfig) -> dict[str, str]:
    """Prepare the printed check and the figures quoted for the missing test targets."""
    diagnostics = json.loads((config.analysis_dir / "holdout_diagnostics.json").read_text(encoding="utf-8"))
    observed, missing = (diagnostics["missing_targets"][label] for label in ("observed", "missing"))
    percent = lambda share: f"{100 * share:.1f}".replace(".", ",") + "%"
    return {
        "evidence_missing_targets": console_block(
            "Ore dei target mancanti (pm25 diagnose-test)", missing_target_lines(diagnostics)
        ),
        "missing_target_cases": number(missing["rows"]),
        "missing_target_without_context": number(missing["rows"] - missing["with_context"]),
        "missing_target_median": f"{missing['median']:.0f}",
        "observed_target_median": f"{observed['median']:.0f}",
        "missing_target_share_p90": percent(missing["share_from_p90"]),
        "observed_target_share_p90": percent(observed["share_from_p90"]),
        "missing_target_p90_limit": f"{diagnostics['thresholds']['p90']:.0f}",
    }


def followup_evidence(config: ProjectConfig) -> dict[str, str]:
    """Prepare the station, band and residual checks quoted from the saved diagnostics."""
    development, diagnostics, residuals = (
        json.loads((config.analysis_dir / f"{name}_diagnostics.json").read_text(encoding="utf-8"))
        for name in ("development", "holdout", "residual")
    )
    result = {
        "evidence_test_counts": console_block(
            "Casi del test (pm25 evaluate-test)",
            holdout_count_lines(json.loads(config.holdout_summary.read_text(encoding="utf-8"))),
        ),
        "evidence_development_stations": console_block(
            "Stazioni nello sviluppo (pm25 analyze-data)", profile_sections(development)["stations"]
        ),
        "evidence_station_change": console_block(
            "Confronto per stazione (pm25 diagnose-test)", station_change_lines(diagnostics)
        ),
        "evidence_band_change": console_block("Confronto per fascia (pm25 diagnose-test)", band_change_lines(diagnostics)),
        "evidence_residual_acf": console_block(
            "Autocorrelazione dei residui (pm25 diagnose-residuals)", residual_autocorrelation_lines(residuals)
        ),
    }
    stations = {group["group"]: group["metrics"] for group in diagnostics["groups"]["station"]}
    dingling = stations["Dingling"]
    for family in ("ridge", "boosting"):
        local, network = dingling[f"{family}_local"], dingling[f"{family}_network"]
        result[f"dingling_{family}_change"] = number(network["mae"] - local["mae"], signed=True)
        result[f"dingling_{family}_bias_local"] = number(local["bias"], signed=True)
        result[f"dingling_{family}_bias_network"] = number(network["bias"], signed=True)
        acf = residuals["models"][f"{family}_network"]["autocorrelation"]
        for lag in (1, 6, 24):
            result[f"acf_{family}_{lag}"] = number(acf["mean"][lag])
        at_six = [series[6] for series in acf["by_station"].values()]
        result[f"acf_{family}_6_min"], result[f"acf_{family}_6_max"] = number(min(at_six)), number(max(at_six))
        for band, group in zip(("low", "mid", "high"), diagnostics["groups"]["band"]):
            local, network = group["metrics"][f"{family}_local"], group["metrics"][f"{family}_network"]
            share = abs(100 * (network["mae"] - local["mae"]) / local["mae"])
            result[f"gain_share_{family}_{band}"] = f"{share:.1f}".replace(".", ",") + "%"
            result[f"band_bias_{family}_{band}"] = number(network["bias"], signed=True)
    median = next(box["med"] for box in development["station_boxes"] if box["label"] == "Dingling")
    result["dingling_median"] = f"{median:.0f}"
    for station in ("Dingling", "Changping", "Huairou"):
        result[f"{station.lower()}_correlation"] = number(
            mean_station_correlation(development["station_pairs"], station)
        )
    return result


def quality_evidence(summary: DataSummary) -> dict[str, str]:
    """Format the inspected source row and station coverage from the quality summary."""
    first = summary["first_row"]
    counts = summary["missing_by_column"]["PM2.5"]
    hours = summary["hours_by_station"]
    dimensions = f"{number(summary['row_count'])} × {summary['column_count']}"
    return {
        "evidence_dimensions": dimensions,
        "evidence_dev_missing": console_block(
            "Mancanti nello sviluppo (pm25 inspect-data)", format_development_missing(summary)
        ),
        "evidence_runs": console_block("Sequenze di ore mancanti (pm25 inspect-data)", format_missing_runs(summary)),
        "evidence_quality": table(("Controllo salvato", "Esito"), [
            ("Righe × colonne", dimensions),
            ("Stazioni", number(summary["station_count"])),
            ("Coppie attese e presenti", f"{number(sum(item['expected'] for item in hours.values()))} / "
             f"{number(sum(item['observed'] for item in hours.values()))}"),
            ("Coppie duplicate / assenti / fuori calendario", " / ".join(
                number(sum(item[key] for item in hours.values()))
                for key in ("duplicate_keys", "missing", "outside_calendar")
            )),
            ("PM₂.₅ mancante", f"{number(counts['na'])} NA, {number(counts['blank'])} vuoti "
             f"({number(100 * counts['share'])}%)"),
        ]),
        "evidence_split": console_block("Divisione cronologica (pm25 inspect-data)", format_split(summary)),
        "evidence_overview": console_block("Dimensioni e periodo (pm25 inspect-data)", format_overview(summary)),
        "evidence_missing_columns": console_block(
            "Valori mancanti per colonna (pm25 inspect-data)", format_missing_columns(summary),
        ),
        "evidence_source_row": console_block(
            "Prima riga letta dal codice (pm25 inspect-data)", format_first_row(first),
        ),
        "evidence_station_hours": console_block(
            "Controllo di stazione e ora (pm25 inspect-data)", format_station_hours(summary),
        ),
        "evidence_archive": STATION_ARCHIVE_NAME,
        "evidence_archive_digest": summary["archive_sha256"],
    }


def first_csv_row(path: Path) -> dict[str, str]:
    with open_gzip(path, "rt", encoding="utf-8", newline="") as stream:
        first = next(DictReader(stream), None)
    if first is None:
        raise ValueError(f"No data rows in {path}. Regenerate the underlying analysis.")
    return first


def development_evidence(config: ProjectConfig, summary: DataSummary) -> str:
    """Trace the first inspected source row through the two development exports."""
    target = first_csv_row(config.target_summary.with_suffix(".csv.gz"))
    features = first_csv_row(config.feature_summary.with_suffix(".csv.gz"))
    first = summary["first_row"]
    source_time = f"{int(first['year']):04d}-{int(first['month']):02d}-{int(first['day']):02d}T{int(first['hour']):02d}:00"
    keys = ("station", "forecast_time", "target_time", "target_pm25")
    if (
        any(target[key] != features[key] for key in keys)
        or (target["station"], target["forecast_time"]) != (first["station"], source_time)
        or (first["PM2.5"] not in ("", "NA") and float(first["PM2.5"]) != float(features["pm25_lag_0h"]))
    ):
        raise ValueError("The first development records do not match the quality, target and feature exports.")
    lags = ", ".join(
        f"{lag} h: {number(float(value)) if (value := features[f'pm25_lag_{lag}h']) else 'mancante'}"
        for lag in config.pm25_lags
    )
    truth = number(float(target["target_pm25"])) if target["target_pm25"] else "mancante"
    network = ", ".join(
        f"{name} = {number(float(value)) if (value := features[key]) else 'mancante'}"
        for name, key in (("mediana", "other_pm25_median"), ("IQR", "other_pm25_iqr"))
    )
    return table(("Passaggio", "Estratto salvato"), [
        ("Chiave e PM₂.₅ iniziale", f"{first['station']}, {source_time}, PM₂.₅ = {first['PM2.5']}"),
        ("Target", f"{target['target_time']}, PM₂.₅ = {truth}, stato {target['target_status']}"),
        ("Ritardi locali", lags),
        ("Rete all'emissione", f"{network}, {features['other_pm25_count']} stazioni"),
    ], right=False)


def prediction_evidence(path: Path) -> str:
    """Show one actual scored test forecast and derive its errors."""
    with open_gzip(path, "rt", encoding="utf-8", newline="") as stream:
        case = next((entry for entry in DictReader(stream) if entry["target_pm25"] and entry["persistence"]), None)
    if case is None:
        raise ValueError(f"No cases shared with persistence in {path}.")
    truth = float(case["target_pm25"])
    rows = []
    for key in ("persistence", "ridge_local", "ridge_network", "boosting_local", "boosting_network"):
        prediction = float(case[key])
        residual = prediction - truth
        rows.append((MODEL_NAMES[key], number(prediction), number(residual, signed=True), number(abs(residual))))
    return (
        f"**{case['station']}**, emissione {case['forecast_time'].replace('T', ' ')}, "
        f"target {case['target_time'].replace('T', ' ')}. "
        f"PM₂.₅ osservato **{number(truth)} µg/m³**.\n\n"
        + table(("Metodo", "Previsto", "Residuo", "Errore assoluto"), rows)
    )


def observed_targets(path: Path, start: str) -> list[float]:
    """Read the measured targets of a saved table from the given target time onwards."""
    with open_gzip(path, "rt", encoding="utf-8", newline="") as stream:
        return [
            float(entry["target_pm25"]) for entry in DictReader(stream)
            if entry["target_pm25"] and entry["target_time"] >= start
        ]


def period_shift_rows(
    config: ProjectConfig, baseline: BaselineSummary, holdout: HoldoutSummary, threshold: float,
) -> str:
    """Describe the measured PM2.5 of the pooled validation blocks and of the final test."""
    periods = (
        (
            "Validazione", config.target_summary.with_suffix(".csv.gz"),
            config.validation_starts[0].isoformat(), baseline["overall"]["mae"],
        ),
        (
            "Test", config.analysis_dir / "holdout_predictions.csv.gz",
            config.test_start.isoformat(), holdout["persistence"]["mae"],
        ),
    )
    rows = []
    for label, path, start, persistence_mae in periods:
        values = observed_targets(path, start)
        rows.append(row(
            label, number(len(values)), number(float(median(values)), digits=0),
            number(quantiles(values, n=10, method="inclusive")[-1], digits=0),
            f"{number(100 * sum(value >= threshold for value in values) / len(values), digits=1)}%",
            number(persistence_mae),
        ))
    return "\n".join(rows)


def interval_rows(config: ProjectConfig, holdout: HoldoutSummary) -> str:
    """Format the saved bootstrap intervals for every block length."""
    result = read_uncertainty(config, holdout)
    intervals = sorted(result["intervals"], key=lambda item: item["block_days"])
    rows = [row(
        "Modello", "Δ MAE", *(f"Blocchi di {item['block_days']} giorni" for item in intervals),
    ), row(":---", "---:", *("---:" for _ in intervals))]
    for name, key in (("Ridge", "ridge"), ("Boosting", "boosting")):
        rows.append(row(
            name, number(result["mae_changes"][key], signed=True),
            *(f"{number(item[key]['lower'], signed=True)} ; {number(item[key]['upper'], signed=True)}"
              for item in intervals),
        ))
    return "\n".join(rows)


def uncertainty_evidence(config: ProjectConfig, holdout: HoldoutSummary) -> str:
    """Use the saved optional uncertainty analysis when available."""
    if not config.uncertainty_summary.is_file():
        return (
            "L'analisi aggiuntiva della variabilità si riproduce con "
            "`uv run --locked pm25 estimate-uncertainty`."
        )
    result = read_uncertainty(config, holdout)
    settings = result["bootstrap"]
    default = next(interval for interval in result["intervals"] if interval["block_days"] == settings["block_days"])
    rows = [
        (
            name, number(result["mae_changes"][key], signed=True),
            number(default[key]["lower"], signed=True), number(default[key]["upper"], signed=True),
        )
        for name, key in (("Ridge", "ridge"), ("Boosting", "boosting"))
    ]
    return (
        f"`estimate-uncertainty` salva `{config.uncertainty_summary.name}`. "
        f"Usa {number(settings['replicates'])} repliche di blocchi di {settings['block_days']} giorni, "
        f"ricampionando insieme gli errori appaiati per giorno e mantenendo fissi i modelli. "
        f"La tabella riporta intervalli percentili al {number(100 * settings['confidence_level'], digits=0)}% "
        "in µg/m³. Il file conserva anche i risultati con le altre durate di blocco provate.\n\n"
        + table(("Modello", "Δ MAE", "Limite inferiore", "Limite superiore"), rows)
    )
