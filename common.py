"""Shared setup for the book's figures and numbers."""
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import vpa_helpers as h

ROOT = Path(__file__).resolve().parent
FIG = ROOT / "figs"
FIG.mkdir(exist_ok=True)
NUM_FILE = ROOT / "numbers.json"
KN = 0.514444

plt.rcParams.update({
    "figure.figsize": (6.2, 3.6), "figure.dpi": 110, "savefig.dpi": 300,
    "font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9, "legend.fontsize": 8,
    "axes.spines.top": False, "axes.axisbelow": True, "axes.spines.right": False, "axes.grid": True,
    "grid.color": "#dddddd", "grid.linewidth": 0.6, "font.family": "DejaVu Sans",
})
C = dict(blue="#1f4e79", orange="#c55a11", green="#548235", grey="#7f7f7f", red="#a50021",
         light="#9dc3e6", sand="#f4b183", teal="#2e8b8b")
SHIP_C = {"Cormorant": C["blue"], "Petrel": C["orange"], "Fulmar": C["green"]}
# Line styles and markers so that series remain distinguishable when printed in greyscale
SHIP_LS = {"Cormorant": "-", "Petrel": "--", "Fulmar": "-."}
SHIP_M = {"Cormorant": "o", "Petrel": "s", "Fulmar": "^"}


PREFIX = {"Cormorant": "MV Cormorant", "Petrel": "MT Petrel", "Fulmar": "MV Fulmar"}
_PREFIX_RE = re.compile(r"(?<!MV )(?<!MT )\b(Cormorant|Petrel|Fulmar)\b")


def prefix_names(text):
    return _PREFIX_RE.sub(lambda m: PREFIX[m.group(1)], text)


def _apply_prefixes(fig):
    import matplotlib.text as mtext
    fig.canvas.draw()
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            labs = [t.get_text() for t in axis.get_ticklabels()]
            if any(_PREFIX_RE.search(l) for l in labs):
                axis.set_ticks(axis.get_ticklocs())
                axis.set_ticklabels([prefix_names(l) for l in labs])
    for t in fig.findobj(mtext.Text):
        txt = t.get_text()
        if txt and _PREFIX_RE.search(txt):
            t.set_text(prefix_names(txt))


def _tidy_axes(fig):
    import matplotlib.dates as mdates
    for ax in fig.axes:
        fmt = ax.xaxis.get_major_formatter()
        if isinstance(fmt, (mdates.AutoDateFormatter, mdates.DateFormatter, mdates.ConciseDateFormatter)):
            loc = mdates.AutoDateLocator(minticks=4, maxticks=8)
            ax.xaxis.set_major_locator(loc)
            x0, x1 = ax.get_xlim()
            width_in = ax.get_position().width * fig.get_figwidth()
            if x1 - x0 < 60:
                ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
            elif x1 - x0 > 700 and width_in < 4.0:
                ax.xaxis.set_major_locator(mdates.YearLocator())
                ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
            else:
                ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc, show_offset=False))
            for t in ax.get_xticklabels():
                t.set_rotation(0); t.set_ha("center")
        groups = getattr(ax, "_event_groups", None)
        if groups:
            x0, x1 = ax.get_xlim()
            prev, rows = None, 1
            row = 0
            for d, labs in groups:
                xf = (mdates.date2num(d) - x0) / (x1 - x0)
                row = (row + 1) % 2 if (prev is not None and xf - prev < 0.22 and row == 0) else 0
                rows = max(rows, row + 1)
                ax.text(d, 1.012 + 0.055 * row, " and ".join(labs), transform=ax.get_xaxis_transform(), ha="center",
                        va="bottom", fontsize=6.5, color="#555555", clip_on=False)
                prev = xf
            ax.set_title(ax.get_title(), pad=14 + 9 * rows, fontsize=ax.title.get_fontsize())


def save(fig, name):
    _apply_prefixes(fig)
    _tidy_axes(fig)
    fig.tight_layout()
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight")
    vec = ROOT / "figs_vector"; vec.mkdir(exist_ok=True)
    fig.savefig(vec / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)


def load_numbers():
    return json.loads(NUM_FILE.read_text(encoding="utf-8")) if NUM_FILE.exists() else {}


def put(key, value):
    d = load_numbers()
    if isinstance(value, (np.floating, np.integer)):
        value = value.item()
    d[key] = value
    # allow_nan=False: a missing value must be written as null, never as NaN, which is not valid JSON
    NUM_FILE.write_text(json.dumps(d, indent=1, default=str, allow_nan=False), encoding="utf-8", newline="\n")


def noon():
    return h.load_noon()


def clean():
    return h.clean_noon()


def events():
    return pd.read_csv(h.data_dir() / "maintenance_log.csv", parse_dates=["event_date"])


def truth_daily():
    return pd.read_csv(ROOT / "truth" / "truth_daily.csv", parse_dates=["date"])


def mark_events(ax, vessel, ymin=None, labels=True):
    """Dashed line at each logged event; events within 45 days share one label, drawn inside the top of the axes."""
    ev = events()
    ev = ev[ev.vessel == vessel].sort_values("event_date")
    names = {"UW_HULL_CLEAN": "hull clean", "PROPELLER_POLISH": "polish", "DRYDOCK_RECOAT": "docking",
             "SPEED_LOG_RECALIBRATED": "log recalibrated", "ME_FUEL_SYSTEM_OVERHAUL": "fuel system overhaul"}
    groups = []
    for _, e in ev.iterrows():
        ax.axvline(e.event_date, color=C["grey"], lw=0.8, ls="--")
        lab = names.get(e.event_type, e.event_type.lower().replace("_", " "))
        if groups and (e.event_date - groups[-1][0]).days <= 45:
            if lab not in groups[-1][1]:
                groups[-1][1].append(lab)
        else:
            groups.append([e.event_date, [lab]])
    if labels:
        ax._event_groups = groups