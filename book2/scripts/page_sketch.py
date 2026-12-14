"""Figure 16.1: the ship page for MT Skua, drawn from the report tables as Power BI should show it."""
import textwrap

import matplotlib.pyplot as plt
import pandas as pd

from plots import PAGE_WIDTH_IN, mark_events, use_style

report = "results/report"
status = pd.read_csv(f"{report}/status.csv").set_index("vessel").loc["Skua"]
months = pd.read_csv(f"{report}/ship_month.csv", parse_dates=["month"])
months = months[months["vessel"] == "Skua"]
events = pd.read_csv(f"{report}/events.csv", parse_dates=["event_date"])
events = events[events["vessel"] == "Skua"]
run = pd.read_csv(f"{report}/run.csv").iloc[0]

use_style()
fig = plt.figure(figsize=(PAGE_WIDTH_IN, 4.6))
top = fig.add_axes([0.02, 0.74, 0.96, 0.24])
top.axis("off")
top.text(0, 1, f"Data to {pd.Timestamp(status['data_to']):%d %B %Y}   |   report run {run['generated_utc']} UTC, "
               f"code {run['code_version']}, reference curve {status['reference_version']}",
         fontsize=7, color="0.35", va="top")
top.text(0, 0.78, "\n".join(textwrap.wrap(status["status"], 80)), fontsize=8.5, va="top", weight="bold")
top.text(0, 0.30, "\n".join(textwrap.wrap("Decision: " + status["decision"], 95)), fontsize=8, va="top")
top.text(0, 0.02, f"Last 90 days: {status['excluded_pct']:.1f} per cent of sea days excluded, "
                  f"queries {status['queries_90d']}. Power from {status['power_source']}.", fontsize=7.5, va="top")

ax = fig.add_axes([0.13, 0.08, 0.84, 0.54])
ax.vlines(months["month"], months["low"], months["high"], color="0.6", linewidth=2.5)
ax.plot(months["month"], months["speed_loss_pct"], "o-", color="black", markersize=2.5)
mark_events(ax, events.assign(event_type=events["event_type"].str.replace("_", " ").str.lower()))
ax.set_ylabel("Speed loss (%)")
ax.set_title("Monthly mean speed loss on calm days, with 95 per cent interval", loc="left")
ax.set_ylim(-14, 6)
for suffix in [".png", ".pdf"]:      # placed by hand, so saved without tight_layout
    fig.savefig(f"results/figure_16_1{suffix}")
plt.close(fig)
