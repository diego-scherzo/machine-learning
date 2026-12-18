"""Render Italian-labelled figures from the saved analysis summaries."""

from datetime import date

import numpy as np
from matplotlib import rc_context
from matplotlib.colors import LogNorm
from matplotlib.dates import DateFormatter, MonthLocator
from matplotlib.figure import Figure
from matplotlib.patheffects import withStroke
from matplotlib.ticker import MaxNLocator

from pm25.exploration import ExplorationSummary
from pm25.plot_style import (
    AMBER, AMBER_SCALE, BLUE, BLUE_SCALE, CHART_STYLE, DIVERGING_SCALE, INK, MODEL_STYLE, MUTED_INK, PANEL, PAPER,
    REFERENCE_LINE, SCOPE_STYLE, new_figure, save_figure,
)

UNIT = "µg/m³"
VARIABLE_NAMES = {
    "pm25": f"PM₂.₅ ({UNIT})", "target_pm25": f"PM₂.₅ futuro ({UNIT})", "temp": "Temperatura (°C)",
    "pres": "Pressione (hPa)", "dewp": "Punto di rugiada (°C)", "rain": "Precipitazioni (mm)",
    "wspm": "Velocità del vento (m/s)",
}
FEATURE_LABELS = {
    "hour_sin": "Ora (seno)", "hour_cos": "Ora (coseno)", "month_sin": "Mese (seno)", "month_cos": "Mese (coseno)",
    "pm25_lag_0h": "PM₂.₅ a t", "pm25_lag_1h": "PM₂.₅ a t−1", "pm25_lag_6h": "PM₂.₅ a t−6",
    "pm25_lag_24h": "PM₂.₅ a t−24", "temp": "Temperatura", "pres": "Pressione", "dewp": "Punto di rugiada",
    "rain": "Precipitazioni", "wspm": "Velocità vento", "network_pc1": "Rete · PC1",
    "network_pc2": "Rete · PC2",
}
BAND_LABELS = {"below_p90": "Sotto P90", "p90_to_p99": "Da P90 a P99", "at_least_p99": "Da P99 in su"}


def monthly_pm25(exploration: ExplorationSummary) -> bytes:
    figure = new_figure(3.2)
    axis = figure.subplots()
    monthly = exploration["monthly"]
    dates = [date.fromisoformat(f"{month}-01") for month in monthly]
    axis.plot(dates, [values["median"] for values in monthly.values()], color=BLUE, label="Mediana")
    axis.plot(dates, [values["p90"] for values in monthly.values()], color=AMBER, linestyle="--", label="90° percentile")
    axis.set(ylabel=f"PM₂.₅ ({UNIT})", ylim=(0, None))
    if len(dates) > 1:
        axis.set_xlim(dates[0], dates[-1])
    axis.xaxis.set_major_locator(MonthLocator(bymonth=(1, 7)))
    axis.xaxis.set_major_formatter(DateFormatter("%m/%Y"))
    axis.grid(axis="y")
    axis.legend(loc="lower center", bbox_to_anchor=(.5, 1.01), ncol=2)
    return save_figure(figure)


def histogram(axis, summary: dict, label: str) -> None:
    hist = summary["histogram"]
    if hist is None:
        axis.text(.5, .5, "Nessuna misura", ha="center", transform=axis.transAxes)
    else:
        axis.stairs(hist["counts"], hist["edges"], edgecolor=BLUE, facecolor=BLUE_SCALE(.28),
                    fill=True, linewidth=.9)
        axis.set_yscale("log")
        axis.set_ylim(bottom=.8)
    axis.set(xlabel=label, ylabel="Frequenza (scala log)")
    axis.grid(axis="y")


def label_colorbar(figure, image, axes, label: str, *, shrink: float = 1) -> None:
    bar = figure.colorbar(image, ax=axes, label=label, fraction=.055, pad=.025, shrink=shrink)
    bar.outline.set_linewidth(.5)


def station_heatmap(figure: Figure, axis, development: dict, *, compact: bool) -> None:
    stations = development["stations"]
    index = {station: i for i, station in enumerate(stations)}
    matrix = np.eye(len(stations))
    for pair in development["station_pairs"]:
        a, b = index[pair["station_a"]], index[pair["station_b"]]
        matrix[a, b] = matrix[b, a] = np.nan if pair["pearson_r"] is None else pair["pearson_r"]
    minimum = float(np.nanmin(matrix))
    triangle = None if compact else np.tril(np.ones(matrix.shape))
    heatmap = axis.imshow(matrix, vmin=max(-1, min(.75, minimum)), vmax=1, cmap=BLUE_SCALE,
                          interpolation="nearest", alpha=triangle)
    label_size = 7 if compact else 9
    axis.set_xticks(range(len(stations)), stations, rotation=55 if compact else 45, ha="right",
                    rotation_mode="anchor", fontsize=label_size)
    axis.set_yticks(range(len(stations)), stations, fontsize=label_size)
    if not compact:
        for i, j in zip(*np.tril_indices(len(stations)), strict=True):
            if np.isfinite(matrix[i, j]):
                rgb = heatmap.cmap(heatmap.norm(matrix[i, j]))[:3]
                luminance = np.dot(rgb, (.2126, .7152, .0722))
                axis.text(j, i, f"{matrix[i, j]:.2f}".replace(".", ","), ha="center", va="center",
                          fontsize=8, color=PAPER if luminance < .52 else INK)
    label_colorbar(figure, heatmap, axis, "r di Pearson", shrink=.85)
    axis.set_title("Correlazioni alla stessa ora")


def autocorrelation_figure(acf: dict) -> bytes:
    """Draw each station's PM2.5 autocorrelation with their mean, marking the lags used as inputs."""
    figure = new_figure(3.3)
    axis = figure.subplots()
    lags = np.arange(acf["max_lag"] + 1)
    for index, series in enumerate(acf["by_station"].values()):
        axis.plot(lags, series, color=BLUE, alpha=.28, linewidth=.9, label="Singole stazioni" if index == 0 else None)
    axis.plot(lags, acf["mean"], color=AMBER, linewidth=2.1, label="Media delle stazioni")
    for lag in acf["model_lags"]:
        axis.axvline(lag, **REFERENCE_LINE)
        axis.text(lag + .6, .98, f"{lag} h", color=MUTED_INK, fontsize=8, va="top", ha="left")
    axis.set(xlabel="Ritardo (ore)", ylabel="Autocorrelazione del PM₂.₅", xlim=(0, acf["max_lag"]), ylim=(0, 1.02))
    axis.set_xticks(range(0, acf["max_lag"] + 1, 6))
    axis.grid(axis="y")
    axis.legend(loc="upper right", bbox_to_anchor=(1, .9))
    return save_figure(figure)


def feature_correlation_figure(correlation: dict) -> bytes:
    """Draw the lower triangle of the feature correlation matrix with the coefficients written in the cells."""
    columns = correlation["columns"]
    matrix = np.asarray(correlation["matrix"])
    figure = new_figure(6.4, width=7.2)
    axis = figure.subplots()
    lower = np.tril(np.ones(matrix.shape))
    heatmap = axis.imshow(matrix, vmin=-1, vmax=1, cmap=DIVERGING_SCALE, interpolation="nearest", alpha=lower)
    labels = [FEATURE_LABELS[column] for column in columns]
    axis.set_xticks(range(len(columns)), labels, rotation=55, ha="right", rotation_mode="anchor", fontsize=7.5)
    axis.set_yticks(range(len(columns)), labels, fontsize=7.5)
    for i, j in zip(*np.tril_indices(len(columns)), strict=True):
        if i != j:
            text = f"{round(matrix[i, j], 2) + 0.:.2f}".replace(".", ",").replace("-", "−")
            axis.text(j, i, text, ha="center", va="center", fontsize=5.8,
                      color=PAPER if abs(matrix[i, j]) > .78 else INK)
    label_colorbar(figure, heatmap, axis, "r di Pearson", shrink=.8)
    return save_figure(figure)


def share_bars(axis, shares: dict, title: str, *, rotation: int = 0) -> None:
    axis.bar(list(shares), [100 * share for share in shares.values()], color=BLUE)
    axis.tick_params(axis="x", labelrotation=rotation)
    axis.set(title=title, ylabel="Superamenti (%)")
    axis.grid(axis="y")


def wind_figure(counts: dict, conditions: dict) -> bytes:
    """How often each wind occurs and how often an event follows it six hours later."""
    figure = new_figure(6, width=8.1)
    axes = figure.subplot_mosaic([["counts", "counts"], ["direction", "speed"]])
    axis = axes["counts"]
    axis.bar(["Mancante" if name == "(missing)" else name for name in counts], list(counts.values()),
             color=[AMBER if name == "(missing)" else BLUE for name in counts])
    axis.tick_params(axis="x", labelrotation=55)
    axis.set(ylabel="Righe", title="Frequenza delle direzioni nello sviluppo")
    axis.grid(axis="y")
    share_bars(axes["direction"], conditions["wind_direction"], "Superamenti 6 ore dopo, per direzione", rotation=90)
    speed = {item["band"]: item["share"] for item in conditions["wind_speed"]}
    share_bars(axes["speed"], speed, "Superamenti 6 ore dopo, per velocità")
    axes["speed"].set_xlabel("Vento all’emissione (m/s)")
    return save_figure(figure)


def target_balance_figure(summary: dict, balance: dict) -> bytes:
    """The target distribution with the event threshold, and how the share of events changes."""
    figure = new_figure(6, width=8.1)
    values, months, hours, stations = figure.subplots(2, 2).flat
    histogram(values, summary, VARIABLE_NAMES["target_pm25"])
    values.axvline(balance["threshold"], color=AMBER, linewidth=1.5)
    values.set_title(f"Target e soglia P90 ({balance['threshold']:g})")
    names = ("Gen", "Feb", "Mar", "Apr", "Mag", "Giu", "Lug", "Ago", "Set", "Ott", "Nov", "Dic")
    share_bars(months, {names[int(month) - 1]: share for month, share in balance["by_month"].items()},
               "Superamenti per mese", rotation=90)
    share_bars(hours, balance["by_hour"], "Superamenti per ora del target")
    hours.set_xticks(range(0, 24, 3))
    share_bars(stations, balance["by_station"], "Superamenti per stazione", rotation=90)
    stations.tick_params(axis="x", labelsize=7.5)
    return save_figure(figure)


def development_figures(development: dict) -> dict[str, bytes]:
    figures = {}
    figure = new_figure(4.6, width=7)
    station_heatmap(figure, figure.subplots(), development, compact=True)
    figures["development_overview"] = save_figure(figure)

    figure = new_figure(7.2, width=7.8)
    for axis, (key, summary) in zip(figure.subplots(4, 2).flat, development["numeric"].items()):
        histogram(axis, summary, VARIABLE_NAMES[key])
    figure.axes[-1].set_axis_off()
    figures["development_histograms"] = save_figure(figure)

    figure = new_figure(5.3, width=7)
    station_heatmap(figure, figure.subplots(), development, compact=False)
    figures["station_correlations"] = save_figure(figure)

    figure = new_figure(3.65, width=8.1)
    axis = figure.subplots()
    missing = [[np.nan if item is None else 100 * item["share"] for item in row] for row in development["missing_cells"]]
    heatmap = axis.imshow(missing, aspect="auto", interpolation="nearest", cmap=AMBER_SCALE, vmin=0)
    axis.set_yticks(range(len(development["stations"])), development["stations"], fontsize=8)
    months = development["months"]
    marks = list(range(0, len(months), 4))
    axis.set_xticks(marks, [months[i] for i in marks], rotation=50, ha="right")
    axis.set(xlabel="Mese di osservazione", title="PM₂.₅ mancante per stazione e mese di sviluppo")
    label_colorbar(figure, heatmap, axis, "Misure mancanti (%)")
    figures["station_missingness"] = save_figure(figure)

    figure = new_figure(4)
    axis = figure.subplots()
    axis.bxp(
        development["station_boxes"], showfliers=False, orientation="horizontal", patch_artist=True,
        medianprops={"color": AMBER, "linewidth": 1.5},
        boxprops={"facecolor": BLUE_SCALE(.15), "edgecolor": BLUE},
        whiskerprops={"color": BLUE}, capprops={"color": BLUE},
    )
    axis.invert_yaxis()
    axis.set(xlabel=VARIABLE_NAMES["pm25"], title="Distribuzione del PM₂.₅ per stazione")
    axis.grid(axis="x")
    figures["station_boxplots"] = save_figure(figure)

    figures["wind_frequencies"] = wind_figure(development["wind_counts"], development["conditions"])
    figures["target_balance"] = target_balance_figure(
        development["numeric"]["target_pm25"], development["target_balance"],
    )

    figure = density_pair(
        development["bivariate"], ("pm25_lag_0h", "network_pc1"),
        ("Misura locale", "Altre stazioni: prima componente"),
        "Misura all’emissione", "PM₂.₅ futuro", identity=False,
        x_labels=(f"Misura all’emissione ({UNIT})", "Prima componente all’emissione"),
    )
    figures["development_associations"] = save_figure(figure)
    figures["pm25_autocorrelation"] = autocorrelation_figure(development["autocorrelation"])
    figures["feature_correlations"] = feature_correlation_figure(development["feature_correlation"])
    return figures


def density_pair(
    summaries: dict, keys: tuple[str, str], titles: tuple[str, str],
    xlabel: str, ylabel: str, *, identity: bool, x_labels: tuple[str, str] | None = None,
) -> Figure:
    figure = new_figure(3.15)
    # Panels share the horizontal scale unless each has its own quantity, and therefore its own label.
    axes = figure.subplots(1, 2, sharex=x_labels is None, sharey=True)
    vmax = max(2, *(np.max(summary["counts"]) for summary in summaries.values()))
    labels = x_labels or (f"{xlabel} ({UNIT})",) * 2
    for axis, key, title, label in zip(axes, keys, titles, labels, strict=True):
        counts = summaries[key]
        x_edges, y_edges = counts["x_edges"], counts["y_edges"]
        z = np.asarray(counts["counts"]).T
        image = axis.pcolormesh(x_edges, y_edges, np.ma.masked_equal(z, 0), cmap=BLUE_SCALE.with_extremes(bad=PANEL),
                                norm=LogNorm(vmin=1, vmax=vmax))
        if identity:
            axis.set_aspect("equal", adjustable="box")
            line, = axis.plot(x_edges, x_edges, **REFERENCE_LINE)
            line.set_path_effects([withStroke(linewidth=2.5, foreground=PAPER)])
        axis.set(title=title, xlabel=label)
    axes[0].xaxis.set_major_locator(MaxNLocator(nbins=5))
    axes[0].yaxis.set_major_locator(MaxNLocator(nbins=5))
    axes[0].set_ylabel(f"{ylabel} ({UNIT})")
    label_colorbar(figure, image, axes, "Casi per cella (scala log)")
    return figure


def group_mae_change(row: dict, model: str) -> float:
    metrics = row["metrics"]
    return metrics[f"{model}_network"]["mae"] - metrics[f"{model}_local"]["mae"]


def plot_validation_changes(axis, models: dict) -> None:
    for model, summary in models.items():
        periods = [f"{fold['start'][5:7]}/{fold['start'][:4]}" for fold in summary["folds"]]
        axis.plot(periods, [fold["mae_change"] for fold in summary["folds"]], **MODEL_STYLE[model])
    style_mae_period_axis(axis)


def style_mae_period_axis(axis) -> None:
    axis.axhline(0, **REFERENCE_LINE)
    axis.grid(axis="y")


def period_variability_figure(models: dict, monthly: list[dict]) -> bytes:
    figure = new_figure(2.7)
    left, right = figure.subplots(1, 2, sharey=True)
    plot_validation_changes(left, models)
    months = [f"{row['group'][5:7]}/{row['group'][:4]}" for row in monthly]
    for model, style in MODEL_STYLE.items():
        right.plot(months, [group_mae_change(row, model) for row in monthly], **style)
    style_mae_period_axis(right)
    lower, upper = left.get_ylim()
    left.set_ylim(lower, upper)
    for axis, title, xlabel in ((left, "Validazione", "Inizio del blocco"),
                                (right, "Test finale", "Mese del target")):
        axis.set(title=title, xlabel=xlabel)
        axis.tick_params(axis="x", labelrotation=25)
        axis.axhspan(lower, 0, color=BLUE_SCALE(.15), alpha=.55, linewidth=0, zorder=0)
    left.set_ylabel(f"Δ MAE ({UNIT})")
    right.legend()
    return save_figure(figure)


def sensitivity_figures(sensitivity: dict) -> dict[str, bytes]:
    figure = new_figure(3)
    for axis, family, xlabel in zip(figure.subplots(1, 2), ("ridge", "boosting"), ("Ridge · α", "Boosting · foglie")):
        runs = sorted((float(setting), result) for setting, result in sensitivity[family].items())
        settings = [f"{setting:g}".replace(".", ",") for setting, _ in runs]
        style = MODEL_STYLE[family]
        for scope, scope_style in SCOPE_STYLE.items():
            axis.plot(settings, [result["overall"][scope]["mae"] for _, result in runs],
                      marker=style["marker"], color=style["color"], **scope_style)
        axis.set(xlabel=xlabel, ylabel=f"MAE ({UNIT})")
        axis.grid(axis="y")
        axis.legend()
    return {"validation_sensitivity": save_figure(figure)}


def search_figure(search: dict) -> bytes:
    """Show the validation and training MAE of the searched Ridge penalties and boosting iterations."""
    figure = new_figure(3.0)
    left, right = figure.subplots(1, 2)
    ridge_style = MODEL_STYLE["ridge"]
    alphas = [item["alpha"] for item in search["ridge"]]
    for scope, scope_style in SCOPE_STYLE.items():
        left.plot(alphas, [item[scope]["validation_mae"] for item in search["ridge"]],
                  marker=ridge_style["marker"], color=ridge_style["color"], **scope_style)
    left.set(xscale="log", xlabel="Ridge · α", ylabel=f"MAE di validazione ({UNIT})")
    left.grid(axis="y")
    left.legend()

    fixed = search["fixed_boosting"]
    leaves = fixed["max_leaf_nodes"]
    rates = sorted({item["learning_rate"] for item in search["boosting"]})
    for rate, shade in zip(rates, np.linspace(.45, 1, len(rates)), strict=True):
        runs = sorted(
            (item for item in search["boosting"] if item["max_leaf_nodes"] == leaves and item["learning_rate"] == rate),
            key=lambda item: item["max_iter"],
        )
        right.plot([item["max_iter"] for item in runs], [item["network"]["validation_mae"] for item in runs],
                   color=AMBER_SCALE(shade), marker="D", markersize=3.5,
                   label=f"Validazione, η = {rate:g}".replace(".", ","))
        if rate == fixed["learning_rate"]:
            right.plot([item["max_iter"] for item in runs], [item["network"]["training_mae"] for item in runs],
                       color=AMBER_SCALE(shade), linestyle=":", label="Addestramento, η = 0,1")
    right.axvline(fixed["max_iter"], **REFERENCE_LINE)
    right.set(xlabel=f"Boosting · iterazioni ({leaves} foglie)", ylabel=f"MAE ({UNIT})")
    right.grid(axis="y")
    right.legend()
    return save_figure(figure)


def holdout_figures(diagnostics: dict) -> dict[str, bytes]:
    figures = {}
    for family, style in MODEL_STYLE.items():
        label = style["label"]
        figure = density_pair(
            diagnostics["predicted_observed"], (f"{family}_local", f"{family}_network"),
            (f"{label} locale", f"{label} con altre stazioni"),
            "Osservato", "Previsto", identity=True,
        )
        figures[f"holdout_{family}_predictions"] = save_figure(figure)

    return figures


def residual_figure(residuals: dict) -> bytes:
    """Plot residuals against predictions and against normal quantiles for the network configurations."""
    figure = new_figure(8.4, width=8)
    axes = figure.subplots(3, 2).flatten()
    x_edges, y_edges = residuals["x_edges"], residuals["y_edges"]
    peak = max(np.max(item["density"]["counts"]) for item in residuals["models"].values())
    image = None
    for axis, (model, details) in zip(axes[:4], residuals["models"].items(), strict=True):
        counts = np.asarray(details["density"]["counts"]).T
        image = axis.pcolormesh(x_edges, y_edges, np.ma.masked_equal(counts, 0),
                                cmap=BLUE_SCALE.with_extremes(bad=PANEL), norm=LogNorm(vmin=1, vmax=peak))
        axis.axhline(0, **REFERENCE_LINE)
        axis.set(title=MODEL_STYLE[model.split("_")[0]]["label"], xlabel=f"Previsto ({UNIT})")
    for axis in (axes[0], axes[2]):
        axis.set_ylabel(f"Previsto − osservato ({UNIT})")
    for model, details in residuals["models"].items():
        style = MODEL_STYLE[model.split("_")[0]]
        quantiles = details["quantiles"]
        axes[4].plot(quantiles["normal"], quantiles["empirical"], color=style["color"], marker=style["marker"],
                     markersize=2.5, linewidth=.9, label=style["label"])
    low, high = axes[4].get_xlim()
    axes[4].plot([low, high], [low, high], **REFERENCE_LINE)
    axes[4].set(title="Quantili", xlabel=f"Normale ({UNIT})", ylabel=f"Residui ({UNIT})")
    axes[4].legend()
    axes[5].set_axis_off()
    label_colorbar(figure, image, axes[:4], "Casi per cella (scala log)")
    return save_figure(figure)


def render_report_figures(
    exploration: ExplorationSummary, development: dict, diagnostics: dict,
    ridge: dict, forest: dict, boosting: dict, knn: dict, sensitivity: dict, search: dict, residuals: dict,
) -> dict[str, bytes]:
    """Render every figure under one local plotting style."""
    models = {"ridge": ridge, "forest": forest, "boosting": boosting, "knn": knn}
    with rc_context(CHART_STYLE):
        return {
            "monthly_pm25": monthly_pm25(exploration),
            **development_figures(development),
            **sensitivity_figures(sensitivity),
            "hyperparameter_search": search_figure(search),
            **holdout_figures(diagnostics),
            "period_variability": period_variability_figure(models, diagnostics["groups"]["month"]),
            "residual_diagnostics": residual_figure(residuals),
        }
