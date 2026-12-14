"""Plotting style and helpers for figures that print well in greyscale (Chapter 8),
with period_medians added in Exercise 8.6."""
from pathlib import Path

import matplotlib.pyplot as plt

PAGE_WIDTH_IN = 5.4          # text width of a 7 x 10 in page with 22 and 19 mm margins
GREYS = ["black", "0.45", "0.72"]
MARKERS = ["o", "s", "^", "D"]
LINES = ["-", "--", ":", "-."]


def use_style():
    """Small, legible type and plain axes, set once at the start of a script."""
    plt.rcParams.update({
        "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9,
        "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.prop_cycle": plt.cycler(color=GREYS),
        "lines.linewidth": 1.0, "savefig.dpi": 300,
    })


def figure(rows=1, height_in=2.4, sharex=True):
    """A figure the width of the printed page, with one panel per row."""
    fig, axes = plt.subplots(rows, 1, figsize=(PAGE_WIDTH_IN, height_in * rows),
                             sharex=sharex, squeeze=False)
    return fig, list(axes[:, 0])


def mark_events(ax, events, date_column="event_date", label_column="event_type"):
    """Dashed vertical lines at maintenance events, labelled at the top of the panel."""
    for _, event in events.iterrows():
        ax.axvline(event[date_column], color="0.35", linestyle="--", linewidth=0.8)
        ax.annotate(event[label_column], xy=(event[date_column], 1.0),
                    xycoords=("data", "axes fraction"), rotation=90,
                    ha="right", va="top", fontsize=7, color="0.35",
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})


def period_medians(ax, table, value_column, period_column, time_column="report_utc"):
    """Draw the median of each period as a horizontal line from its first day to its last."""
    for _, period in table.groupby(period_column):
        level = period[value_column].median()
        ax.plot([period[time_column].min(), period[time_column].max()], [level, level],
                color="black", linewidth=1.5)


def save(fig, name, folder="results"):
    """Write the figure as PNG for screens and PDF for print, then close it."""
    Path(folder).mkdir(exist_ok=True)
    fig.tight_layout()
    for suffix in [".png", ".pdf"]:
        fig.savefig(Path(folder) / f"{name}{suffix}")
    plt.close(fig)
