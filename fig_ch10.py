"""Figures for Chapter 10."""
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from common import *


def f10_1_pipeline():
    fig, ax = plt.subplots(figsize=(6.6, 3.9)); ax.axis("off")

    def box(x, y, t, w=0.2, hh=0.13, fc="#eef3f8", ec=None):
        ax.add_patch(FancyBboxPatch((x - w / 2, y - hh / 2), w, hh, boxstyle="round,pad=0.01", fc=fc, ec=ec or C["blue"], lw=0.9))
        ax.text(x, y, t, ha="center", va="center", fontsize=6.6)

    def arr(a, b, col=None):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=7, color=col or C["grey"], lw=0.8))

    srcs = [(0.1, 0.86, "Noon reports\n(e-mail, portal, CSV)"), (0.1, 0.66, "Logger / AMS\n(15 s to 15 min)"),
            (0.1, 0.46, "Hindcast weather\nand current"), (0.1, 0.26, "Bunker notes, PMS,\ninspection reports")]
    for x, y, t in srcs:
        box(x, y, t, fc="#f4f4f4", ec=C["grey"])
        arr((0.2, y), (0.28, 0.56))
    box(0.37, 0.56, "Raw store\n(unchanged, dated)", w=0.17)
    arr((0.455, 0.56), (0.5, 0.56))
    box(0.59, 0.56, "Parse, harmonise,\nquality flags", w=0.17)
    arr((0.675, 0.56), (0.72, 0.56))
    box(0.81, 0.56, "Clean tables\n(one per grain)", w=0.17)
    for y, t in ((0.86, "Hull and engine\nmodels"), (0.26, "Regulatory\ncalculations")):
        box(0.81, y, t, w=0.17)
        arr((0.81, 0.62 if y > 0.5 else 0.5), (0.81, y - 0.065 if y > 0.5 else y + 0.065))
    box(0.81, 0.06, "Reports, alarms,\ndashboards", w=0.17, fc="#e9f2e4", ec=C["green"])
    arr((0.81, 0.195), (0.81, 0.125))
    ax.annotate("", xy=(0.905, 0.07), xytext=(0.905, 0.85),
                arrowprops=dict(arrowstyle="-|>", color=C["grey"], lw=0.8, connectionstyle="arc3,rad=-0.35"))
    ax.text(0.59, 0.38, "rules, versions and\nparsers kept in git", ha="center", fontsize=6.3, color=C["grey"], style="italic")
    ax.text(0.37, 0.38, "never edited;\nre-runnable", ha="center", fontsize=6.3, color=C["grey"], style="italic")
    ax.set_xlim(-0.03, 1.0); ax.set_ylim(-0.05, 0.97)
    ax.set_title("A performance data pipeline", fontsize=9)
    save(fig, "f10_1_pipeline")


def f10_2_latency():
    rows = [("Petrel log drift", "2024-11-30", "2024-12-05", "2025-02-10"),
            ("Cormorant after Santos", "2025-02-17", "2025-02-20", "2025-06-10"),
            ("Cormorant fuel balance", "2025-02-20", "2025-02-27", None),
            ("Fulmar fuel system", "2025-08-10", "2025-08-14", "2025-11-20")]
    fig, ax = plt.subplots(figsize=(6.4, 2.6))
    for i, (lab, sig, dec, act) in enumerate(rows[::-1]):
        s, d = pd.Timestamp(sig), pd.Timestamp(dec)
        ax.plot([s, d], [i, i], color=C["blue"], lw=5, solid_capstyle="butt")
        if act:
            a = pd.Timestamp(act)
            ax.plot([d, a], [i, i], color=C["red"], lw=5, alpha=0.55, solid_capstyle="butt")
            ax.text(a + pd.Timedelta(days=4), i, f"{(a - d).days} days", va="center", fontsize=7)
        else:
            ax.text(d + pd.Timedelta(days=4), i, "answer not recorded", va="center", fontsize=7, color=C["grey"])
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows[::-1]], fontsize=7.5)
    ax.plot([], [], color=C["blue"], lw=5, label="signal to decision (desk)")
    ax.plot([], [], color=C["red"], lw=5, alpha=0.55, label="decision to action (fleet)")
    ax.legend(frameon=False, fontsize=7, loc="upper right"); ax.grid(axis="y", visible=False)
    ax.set_title("Companion fleet, 2024 to 2025: where the time went", fontsize=9)
    fig.autofmt_xdate()
    save(fig, "f10_2_latency")


if __name__ == "__main__":
    f10_1_pipeline(); f10_2_latency()
