"""Draw the figures that summarise the protocol and the results already printed by the commands."""

import csv
import gzip
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
from matplotlib import rc_context
from matplotlib.dates import DateFormatter, DayLocator, MonthLocator, date2num
from matplotlib.patches import Patch

from pm25.analysis_figures import BAND_LABELS, FEATURE_LABELS, UNIT, group_mae_change
from pm25.config import ProjectConfig
from pm25.plot_style import (
    AMBER, BLUE, BLUE_SCALE, CHART_STYLE, GREEN, INK, MODEL_STYLE, MUTED_INK, REFERENCE_LINE, new_figure, save_figure,
)
from pm25.report_evidence import read_uncertainty
from pm25.results import SavedResults

MODELS = ("ridge", "forest", "boosting", "knn")
# The k-NN has no training error: each training row is its own neighbour.
TRAINED_MODELS = ("ridge", "forest", "boosting")
TRAIN_COLOR = BLUE_SCALE(.22)
EXAMPLE_STATION = "Aotizhongxin"
EXAMPLE_HALF_WINDOW = timedelta(days=7)


def comma(value: float, digits: int = 2, *, sign: bool = False) -> str:
    return f"{value:{'+' if sign else ''}.{digits}f}".replace(".", ",")


def as_date(value: str | date) -> date:
    return value if isinstance(value, date) else datetime.fromisoformat(value).date()


def protocol_timeline(config: ProjectConfig, results: SavedResults) -> bytes:
    """Show which months train and which months are scored in each validation block and in the test."""
    start = as_date(results.quality["start"])
    end = as_date(results.quality["end"]) + timedelta(days=1)
    boundaries = [*config.validation_starts, config.test_start]
    rows = [(f"Blocco {i + 1}", first, last, AMBER) for i, (first, last) in
            enumerate(zip(boundaries[:-1], boundaries[1:], strict=True))]
    rows.append(("Test finale", config.test_start, end, GREEN))
    figure = new_figure(2.6, width=8)
    axis = figure.subplots()
    for y, (_, first, last, color) in enumerate(rows):
        axis.barh(y, date2num(first) - date2num(start), left=date2num(start), color=TRAIN_COLOR, height=.62)
        axis.barh(y, date2num(last) - date2num(first), left=date2num(first), color=color, height=.62)
    axis.set_yticks(range(len(rows)), [row[0] for row in rows])
    axis.invert_yaxis()
    axis.axvline(date2num(config.test_start), **REFERENCE_LINE)
    axis.xaxis.set_major_locator(MonthLocator(bymonth=(1, 7)))
    axis.xaxis.set_major_formatter(DateFormatter("%m/%Y"))
    axis.set_xlim(date2num(start), date2num(end))
    axis.legend(
        handles=[Patch(color=TRAIN_COLOR, label="Addestramento"), Patch(color=AMBER, label="Validazione"),
                 Patch(color=GREEN, label="Test")],
        loc="lower center", bbox_to_anchor=(.5, 1.01), ncol=3,
    )
    return save_figure(figure)


def missing_runs(results: SavedResults) -> bytes:
    """Count the missing sequences and the hours they cover, by length."""
    durations = results.quality["development_pm25_runs"]["by_duration"]
    labels = [f"{name.replace('-', '–')} h" for name in durations]
    figure = new_figure(2.5)
    for axis, key, title in zip(figure.subplots(1, 2), ("runs", "hours"), ("Sequenze", "Ore senza misura"), strict=True):
        values = [item[key] for item in durations.values()]
        bars = axis.bar(labels, values, color=BLUE)
        axis.bar_label(bars, labels=[f"{value:,}".replace(",", ".") for value in values], fontsize=8, padding=2)
        axis.set(title=title, xlabel="Durata della sequenza")
        axis.set_ylim(0, max(values) * 1.16)
        axis.grid(axis="y")
    return save_figure(figure)


def training_validation(results: SavedResults) -> bytes:
    """Compare the error on the training rows with the error on the following blocks."""
    summaries = (results.ridge, results.forest, results.boosting)
    figure = new_figure(2.6)
    axes = figure.subplots(1, 2, sharex=True, sharey=True)
    for axis, scope, title in zip(axes, ("local", "network"), ("Solo la stazione", "Con le altre stazioni"), strict=True):
        for y, (model, summary) in enumerate(zip(TRAINED_MODELS, summaries, strict=True)):
            train, validation = summary["training_mae"][scope], summary["overall"][scope]["mae"]
            color = MODEL_STYLE[model]["color"]
            axis.plot([train, validation], [y, y], color=color, linewidth=1.4)
            axis.plot(train, y, marker="o", markerfacecolor="white", color=color, markersize=7, linestyle="")
            axis.plot(validation, y, marker="o", color=color, markersize=7, linestyle="")
        axis.set(title=title, xlabel=f"MAE ({UNIT})")
        axis.grid(axis="x")
    axes[0].set_yticks(range(3), [MODEL_STYLE[model]["label"] for model in TRAINED_MODELS])
    axes[0].set_ylim(2.5, -.5)
    axes[1].plot([], [], marker="o", markerfacecolor="white", color=INK, linestyle="", label="Addestramento")
    axes[1].plot([], [], marker="o", color=INK, linestyle="", label="Validazione")
    figure.legend(loc="outside upper center", ncol=2)
    return save_figure(figure)


def importance_figure(importance: dict) -> bytes:
    """Draw the MAE increase caused by shuffling each family of inputs and each single input."""
    groups = ("station", "others", "weather", "calendar")
    group_names = ("PM₂.₅ della stazione", "Altre stazioni", "Meteo", "Calendario")
    models = importance["models"]
    columns = sorted(models["ridge"]["columns"],
                     key=lambda name: -sum(models[m]["columns"][name]["increase"] for m in MODELS))
    labels = {**FEATURE_LABELS, "wind_direction": "Direzione vento"}
    figure = new_figure(8.6)
    top, bottom = figure.subplots(2, 1, height_ratios=(1, 2.7))
    for axis, keys, names, section, title in (
        (top, groups, group_names, "groups", "Famiglie di ingressi"),
        (bottom, columns, [labels[name] for name in columns], "columns", "Ingressi singoli"),
    ):
        positions = np.arange(len(keys))
        for offset, model in zip((-.3, -.1, .1, .3), MODELS, strict=True):
            axis.barh(positions + offset, [models[model][section][key]["increase"] for key in keys],
                      height=.19, color=MODEL_STYLE[model]["color"], label=MODEL_STYLE[model]["label"])
        axis.set_yticks(positions, names, fontsize=8)
        axis.invert_yaxis()
        axis.set_title(title)
        axis.grid(axis="x")
        axis.axvline(0, **REFERENCE_LINE)
    top.legend(loc="lower right")
    bottom.set_xlabel(f"Aumento del MAE di validazione ({UNIT})")
    return save_figure(figure)


def test_mae_figure(results: SavedResults) -> bytes:
    """Put the final MAE of every method side by side on the cases that all of them can score."""
    holdout = results.holdout
    persistence = holdout["persistence"]["mae"]
    figure = new_figure(3)
    axis = figure.subplots()
    for y, model in enumerate(MODELS):
        scores = holdout[model]["common"]
        local, network = scores["local"]["mae"], scores["network"]["mae"]
        color = MODEL_STYLE[model]["color"]
        axis.plot([local, network], [y, y], color=color, linewidth=1.6)
        axis.plot(local, y, marker="o", markerfacecolor="white", color=color, markersize=8, linestyle="")
        axis.plot(network, y, marker="o", color=color, markersize=8, linestyle="")
        for value, side in ((local, "left"), (network, "right")):
            axis.annotate(comma(value), (value, y), textcoords="offset points",
                          xytext=(8 if side == "left" else -8, 0), ha=side, va="center", fontsize=8.5)
    axis.axvline(persistence, **REFERENCE_LINE)
    axis.annotate(f"Persistenza {comma(persistence)}", (persistence, -.35), textcoords="offset points",
                  xytext=(-5, 0), ha="right", fontsize=8.5, color=MUTED_INK)
    axis.set_yticks(range(len(MODELS)), [MODEL_STYLE[model]["label"] for model in MODELS])
    axis.set_ylim(len(MODELS) - .5, -.6)
    lowest = min(holdout[model]["common"]["network"]["mae"] for model in MODELS)
    axis.set_xlim(lowest - 1.3, persistence + .3)
    cases = f"{holdout['common_rows']:,}".replace(",", ".")
    axis.set_xlabel(f"MAE sul test ({UNIT}), {cases} casi comuni")
    axis.grid(axis="x")
    axis.plot([], [], marker="o", markerfacecolor="white", color=INK, linestyle="", label="Solo la stazione")
    axis.plot([], [], marker="o", color=INK, linestyle="", label="Con le altre stazioni")
    axis.legend(loc="lower center", bbox_to_anchor=(.5, 1.01), ncol=2)
    return save_figure(figure)


def interval_figure(uncertainty: dict) -> bytes:
    """Draw the confidence interval of each MAE change for the three block lengths."""
    intervals = sorted(uncertainty["intervals"], key=lambda item: item["block_days"])
    figure = new_figure(2.7)
    axis = figure.subplots()
    offsets = np.linspace(-.22, .22, len(intervals))
    for y, model in enumerate(MODELS):
        change = uncertainty["mae_changes"][model]
        color = MODEL_STYLE[model]["color"]
        for offset, item in zip(offsets, intervals, strict=True):
            bounds = item[model]
            main = item["block_days"] == uncertainty["bootstrap"]["block_days"]
            axis.plot([bounds["lower"], bounds["upper"]], [y + offset] * 2, color=color,
                      linewidth=3 if main else 1.3, alpha=1 if main else .7)
            axis.annotate(f"{item['block_days']} g", (bounds["upper"], y + offset), textcoords="offset points",
                          xytext=(5, 0), va="center", fontsize=7, color=MUTED_INK)
        axis.plot(change, y, marker=MODEL_STYLE[model]["marker"], color=color, markersize=7,
                  markerfacecolor="white", linestyle="", zorder=3)
    axis.axvline(0, **REFERENCE_LINE)
    axis.set_yticks(range(len(MODELS)), [MODEL_STYLE[model]["label"] for model in MODELS])
    axis.set_ylim(len(MODELS) - .5, -.5)
    axis.set_xlim(min(item[m]["lower"] for item in intervals for m in MODELS) - .15, .15)
    axis.set_xlabel(f"Δ MAE sul test ({UNIT}), intervallo al 95%")
    axis.grid(axis="x")
    return save_figure(figure)


def read_station_series(path: Path, station: str) -> list[dict]:
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        return [row for row in csv.DictReader(stream) if row["station"] == station]


def forecast_example(predictions: Path) -> bytes:
    """Draw two weeks of one station around the highest measurement it recorded in the test."""
    rows = read_station_series(predictions, EXAMPLE_STATION)
    times = [datetime.fromisoformat(row["target_time"]) for row in rows]
    observed = [float(row["target_pm25"]) if row["target_pm25"] else np.nan for row in rows]
    peak = times[int(np.nanargmax(observed))]
    keep = [i for i, moment in enumerate(times) if abs(moment - peak) <= EXAMPLE_HALF_WINDOW]
    figure = new_figure(3.2, width=8)
    axis = figure.subplots()
    window = [times[i] for i in keep]
    axis.plot(window, [observed[i] for i in keep], color=INK, linewidth=2, label="Misurato")
    for model in MODELS:
        axis.plot(window, [float(rows[i][f"{model}_network"]) for i in keep], color=MODEL_STYLE[model]["color"],
                  linewidth=1, label=MODEL_STYLE[model]["label"])
    axis.xaxis.set_major_locator(DayLocator(interval=2))
    axis.xaxis.set_major_formatter(DateFormatter("%d/%m"))
    axis.set_xlim(window[0], window[-1])
    axis.set(ylabel=f"PM₂.₅ ({UNIT})", xlabel=f"{EXAMPLE_STATION}, ora del target ({peak.year})")
    axis.grid(axis="y")
    axis.legend(loc="lower center", bbox_to_anchor=(.5, 1.01), ncol=5)
    return save_figure(figure)


def autocorrelation_of_residuals(residuals: dict, horizon: int) -> bytes:
    figure = new_figure(2.7)
    axis = figure.subplots()
    for name, details in residuals["models"].items():
        model = name.split("_")[0]
        mean = details["autocorrelation"]["mean"]
        axis.plot(range(1, len(mean)), mean[1:], color=MODEL_STYLE[model]["color"], label=MODEL_STYLE[model]["label"])
    axis.axhline(0, **REFERENCE_LINE)
    axis.axvline(horizon, **REFERENCE_LINE)
    axis.text(horizon + .6, .8, f"{horizon} h: orizzonte", fontsize=8, color=MUTED_INK)
    axis.set(xlabel="Ritardo (ore)", ylabel="Autocorrelazione dei residui", xlim=(1, len(mean) - 1))
    axis.set_xticks([1, *range(6, len(mean), 6)])
    axis.grid(axis="y")
    axis.legend()
    return save_figure(figure)


def station_change(diagnostics: dict) -> bytes:
    """Show the MAE change of every station for the three models."""
    stations = diagnostics["groups"]["station"]
    figure = new_figure(3.9)
    axis = figure.subplots()
    for offset, model in zip((-.27, -.09, .09, .27), MODELS, strict=True):
        style = MODEL_STYLE[model]
        axis.plot([group_mae_change(row, model) for row in stations], np.arange(len(stations)) + offset,
                  marker=style["marker"], color=style["color"], linestyle="", label=style["label"])
    for y in range(len(stations)):
        axis.axhline(y + .5, color="white", linewidth=1.2, zorder=0)
    axis.axvline(0, **REFERENCE_LINE)
    axis.set_yticks(range(len(stations)), [row["group"] for row in stations], fontsize=8)
    axis.set_ylim(len(stations) - .5, -.5)
    axis.set_xlabel(f"Δ MAE ({UNIT}): a sinistra dello zero le altre stazioni aiutano")
    axis.grid(axis="x")
    axis.legend(loc="lower center", bbox_to_anchor=(.5, 1.01), ncol=4)
    return save_figure(figure)


def band_errors(diagnostics: dict) -> bytes:
    """Show how the error and its sign change with the observed concentration."""
    bands = diagnostics["groups"]["band"]
    labels = [BAND_LABELS[row["group"]] for row in bands]
    figure = new_figure(2.9)
    left, right = figure.subplots(1, 2)
    positions = np.arange(len(bands))
    for axis, metric, title in ((left, "mae", "Errore assoluto medio"), (right, "bias", "Residuo medio")):
        for offset, model in zip((-.3, -.1, .1, .3), MODELS, strict=True):
            axis.bar(positions + offset, [row["metrics"][f"{model}_network"][metric] for row in bands],
                     width=.19, color=MODEL_STYLE[model]["color"], label=MODEL_STYLE[model]["label"])
        axis.set_xticks(positions, labels, fontsize=8)
        axis.set(title=title, ylabel=UNIT)
        axis.axhline(0, **REFERENCE_LINE)
        axis.grid(axis="y")
    left.legend()
    right.annotate("sopra zero: sovrastima", (.02, .04), xycoords="axes fraction", fontsize=7.5, color=MUTED_INK)
    return save_figure(figure)


def alert_figure(alerts: dict) -> bytes:
    """Compare the events each method catches and the share of its alerts that are right, by type of event."""
    labels = {
        "persistence": "Persistenza",
        "ridge_local": "Ridge locale", "ridge_network": "Ridge rete",
        "forest_local": "Foresta locale", "forest_network": "Foresta rete",
        "boosting_local": "Boosting locale", "boosting_network": "Boosting rete",
        "knn_local": "k-NN locale", "knn_network": "k-NN rete",
        "logistic_local": "Logistica locale", "logistic_network": "Logistica rete",
    }
    methods = tuple(alerts["methods"])
    positions = np.arange(len(methods))
    figure = new_figure(5.6)
    left, right = figure.subplots(1, 2, sharey=True)
    for offset, key, color, label in (
        (-.19, "recall", GREEN, "Recall"), (.19, "precision", BLUE, "Precisione"),
    ):
        values = [100 * alerts["methods"][method][key] for method in methods]
        left.barh(positions + offset, values, height=.36, color=color, label=label)
        for y, value in zip(positions + offset, values, strict=True):
            left.annotate(f"{comma(value, 1)}%", (value, y), textcoords="offset points", xytext=(3, 0),
                          va="center", fontsize=7)
    for offset, key, color, label in ((-.19, "ongoing", BLUE, "A soglia o sopra"), (.19, "new", AMBER, "Sotto soglia")):
        values = [100 * alerts["methods"][method][key]["hits"] / alerts["methods"][method][key]["events"]
                  for method in methods]
        right.barh(positions + offset, values, height=.36, color=color, label=label)
        for y, value in zip(positions + offset, values, strict=True):
            right.annotate(f"{comma(value, 1)}%", (value, y), textcoords="offset points", xytext=(3, 0),
                           va="center", fontsize=7)
    left.set_yticks(positions, [labels[method] for method in methods], fontsize=8)
    left.invert_yaxis()
    for axis, title in ((left, "Eventi al P90, tutti i casi"), (right, "Recall per livello iniziale")):
        axis.set_xlim(0, 118)
        axis.set_title(title)
        axis.set_xlabel("Quota (%)")
        axis.grid(axis="x")
        axis.legend(loc="upper center", bbox_to_anchor=(.5, -.13), ncol=2, fontsize=7.5)
    return save_figure(figure)


def alert_curve_figure(alerts: dict) -> bytes:
    """Draw recall and precision against the event threshold, and the precision-recall trade-off at P90."""
    figure = new_figure(6.4, width=8.6)
    grid = figure.add_gridspec(2, 2, height_ratios=(1, 1.35))
    by_recall, by_precision = figure.add_subplot(grid[0, 0]), figure.add_subplot(grid[0, 1])
    trade_off = figure.add_subplot(grid[1, :])
    series = [("persistence", "Persistenza", MUTED_INK, "--")] + [
        (f"{model}_network", MODEL_STYLE[model]["label"], MODEL_STYLE[model]["color"], "-") for model in MODELS
    ]
    for axis, key, title in ((by_recall, "recall", "Recall per soglia dell'evento"),
                             (by_precision, "precision", "Precisione per soglia dell'evento")):
        for method, label, color, style in series:
            points = [item for item in alerts["sweep"][method] if item[key] is not None]
            axis.plot([item["threshold"] for item in points], [100 * item[key] for item in points],
                      color=color, linewidth=1.3, linestyle=style, label=label)
        axis.axvline(alerts["threshold"], color=MUTED_INK, linewidth=.8, linestyle=":")
        axis.set_title(title, fontsize=10)
        axis.set_xlabel("Soglia dell'evento (µg/m³)")
        axis.set_ylabel("%")
        axis.grid()
    for method, label, color, style in series + [("logistic_network", "Logistica", "#C08A1E", "-")]:
        points = [item for item in alerts["curves"][method] if item["precision"] is not None]
        trade_off.plot([100 * item["recall"] for item in points], [100 * item["precision"] for item in points],
                       color=color, linewidth=1.4, linestyle=style, label=label)
        scores = alerts["methods"][method]
        trade_off.plot(100 * scores["recall"], 100 * scores["precision"], marker="D", markersize=6, color=color,
                       markeredgecolor="white", linestyle="")
    trade_off.set_title("Evento al P90: ogni livello di segnalazione", fontsize=10)
    trade_off.set_xlabel("Recall (%)")
    trade_off.set_ylabel("Precisione (%)")
    trade_off.grid()
    trade_off.legend(loc="lower left", fontsize=7.5, ncol=2)
    return save_figure(figure)


def components_figure(components: dict) -> bytes:
    """Show the variance explained by each component and the station weights of the first two."""
    figure = new_figure(3.4, width=8.4)
    left, right = figure.subplots(1, 2, width_ratios=(1, 1.25))
    ratios = [100 * value for value in components["explained_ratio"]]
    left.bar(range(1, len(ratios) + 1), ratios, color=BLUE)
    for x, value in enumerate(ratios[:2], start=1):
        left.annotate(f"{comma(value, 1)}%", (x, value), textcoords="offset points", xytext=(0, 3),
                      ha="center", fontsize=8)
    left.set(title="Varianza per componente", xlabel="Componente", ylabel="Quota (%)", ylim=(0, 100))
    left.set_xticks(range(1, len(ratios) + 1))
    left.grid(axis="y")
    positions = np.arange(len(components["stations"]))
    for offset, row, color, label in (
        (-.19, components["loadings"][0], BLUE, "PC1"), (.19, components["loadings"][1], AMBER, "PC2"),
    ):
        right.barh(positions + offset, row, height=.36, color=color, label=label)
    right.set_yticks(positions, components["stations"], fontsize=7.5)
    right.invert_yaxis()
    right.axvline(0, **REFERENCE_LINE)
    right.set(title="Peso delle stazioni", xlabel="Peso")
    right.grid(axis="x")
    right.legend(fontsize=7.5)
    return save_figure(figure)


def render_overview_figures(
    config: ProjectConfig, results: SavedResults, sensitivity: dict, diagnostics: dict, residuals: dict,
    importance: dict, alerts: dict, components: dict,
) -> dict[str, bytes]:
    with rc_context(CHART_STYLE):
        return {
            "station_components": components_figure(components),
            "protocol_timeline": protocol_timeline(config, results),
            "missing_runs": missing_runs(results),
            "training_validation": training_validation(results),
            "permutation_importance": importance_figure(importance),
            "test_mae": test_mae_figure(results),
            "forecast_example": forecast_example(config.analysis_dir / "holdout_predictions.csv.gz"),
            "mae_intervals": interval_figure(read_uncertainty(config, results.holdout)),
            "residual_autocorrelation": autocorrelation_of_residuals(residuals, config.horizon_hours),
            "station_change": station_change(diagnostics),
            "band_errors": band_errors(diagnostics),
            "alert_scores": alert_figure(alerts),
            "alert_curves": alert_curve_figure(alerts),
        }
