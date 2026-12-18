"""Shared typography, colors and export settings for the report figures."""

from io import BytesIO

from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, ScalarFormatter


NAVY = "#172A4A"
GREEN = "#2F7D4F"
INK = "#233149"
MUTED_INK = "#4D5C70"
RULE = "#CCD7E4"
GRID = "#DDE6F0"
PAPER = "#FFFFFF"
PANEL = "#F5F8FC"
BLUE = "#205992"
AMBER = "#A34830"
PURPLE = "#6B4E9B"
MISSING = "#DCE3EA"

MODEL_STYLE = {
    "ridge": {"label": "Ridge", "color": BLUE, "marker": "o"},
    "forest": {"label": "Random Forest", "color": GREEN, "marker": "s"},
    "boosting": {"label": "Boosting", "color": AMBER, "marker": "D"},
    "knn": {"label": "k-NN", "color": PURPLE, "marker": "^"},
}
SCOPE_STYLE = {
    "local": {"label": "Locale", "linestyle": "--"},
    "network": {"label": "Con altre stazioni", "linestyle": "-"},
}
REFERENCE_LINE = {"color": MUTED_INK, "linewidth": 1.05, "linestyle": (0, (3, 3))}

BLUE_SCALE = LinearSegmentedColormap.from_list(
    "pm25_blue", ("#EEF5FC", "#AECBE7", BLUE, NAVY),
).with_extremes(bad=MISSING)
AMBER_SCALE = LinearSegmentedColormap.from_list(
    "pm25_amber", ("#FCF2EB", "#E9B597", AMBER, "#6E2F20"),
).with_extremes(bad=MISSING)

DIVERGING_SCALE = LinearSegmentedColormap.from_list(
    "pm25_diverging", (AMBER, "#F6E4DA", PAPER, "#C9DDF0", BLUE),
).with_extremes(bad=MISSING)

CHART_STYLE = {
    "figure.facecolor": PAPER,
    "axes.facecolor": PANEL,
    "axes.edgecolor": RULE,
    "axes.labelcolor": INK,
    "axes.titlecolor": NAVY,
    "axes.titlesize": 11.5,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.titlepad": 9,
    "axes.labelsize": 9.5,
    "axes.labelpad": 5,
    "axes.linewidth": .8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.axisbelow": True,
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "text.color": INK,
    "xtick.color": MUTED_INK,
    "ytick.color": MUTED_INK,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
    "xtick.major.pad": 5,
    "ytick.major.pad": 5,
    "grid.color": GRID,
    "grid.linewidth": .65,
    "legend.frameon": False,
    "legend.fontsize": 8.5,
    "legend.labelspacing": .45,
    "lines.linewidth": 1.85,
    "lines.markersize": 5,
}


def new_figure(height: float, *, width: float = 7.6) -> Figure:
    return Figure(figsize=(width, height), layout="constrained")


def save_figure(figure: Figure) -> bytes:
    for axis in figure.axes:
        for scale in (axis.xaxis, axis.yaxis):
            if isinstance(scale.get_major_formatter(), ScalarFormatter):
                scale.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}".replace(".", ",")))
    output = BytesIO()
    figure.savefig(output, format="png", dpi=210, facecolor=PAPER, backend="agg")
    return output.getvalue()
