"""Show traceable extracts from the files produced by the analysis."""

from csv import DictReader
from gzip import open as open_gzip
from pathlib import Path
from statistics import median, quantiles

from pm25.baselines import BaselineSummary
from pm25.config import ProjectConfig
from pm25.data import STATION_ARCHIVE_NAME
from pm25.data_checks import DataSummary
from pm25.holdout import HoldoutSummary
from pm25.report_details import MODEL_NAMES, number, row
from pm25.uncertainty import read_uncertainty


def table(headings: tuple[str, ...], rows: list[tuple], *, right: bool = True) -> str:
    alignment = (":---", *("---:" if right else ":---" for _ in headings[1:]))
    return "\n".join((row(*headings), row(*alignment), *(row(*values) for values in rows)))


def quality_evidence(summary: DataSummary) -> dict[str, str]:
    """Format the inspected source row and station coverage from the quality summary."""
    first = summary["first_row"]
    groups = (
        ("Identificazione", ("station", "No", "year", "month", "day", "hour")),
        ("Inquinanti", ("PM2.5", "PM10", "SO2", "NO2", "CO", "O3")),
        ("Meteorologia", ("TEMP", "PRES", "DEWP", "RAIN", "wd", "WSPM")),
    )
    counts = summary["missing_by_column"]["PM2.5"]
    hours = summary["hours_by_station"]
    dimensions = f"{number(summary['row_count'])} × {summary['column_count']}"
    return {
        "evidence_dimensions": dimensions,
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
        "evidence_source_row": table(("Campi", "Valori nella prima riga"), [
            (label, "`" + ", ".join(f"{key} = {first[key]}" for key in keys) + "`") for label, keys in groups
        ], right=False),
        "evidence_station_hours": table(
            ("Stazione", "Righe", "Ore attese", "Presenti", "Duplicate", "Assenti", "Fuori"),
            [
                (station, number(summary["rows_by_station"][station]), *(
                    number(counts[key]) for key in ("expected", "observed", "duplicate_keys", "missing", "outside_calendar")
                ))
                for station, counts in sorted(hours.items())
            ],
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
