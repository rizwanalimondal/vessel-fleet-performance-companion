"""Figures and numbers for Chapters 6, 7 and 8."""
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from common import *

par = h.particulars()
EUR_USD = 1.08


# ---------------------------------------------------------------- Chapter 6
def f6_1_tstar():
    T = np.linspace(30, 400, 200)
    a, C_ = 0.004, 35000
    fig, ax = plt.subplots(figsize=(5.8, 3.2))
    for p, col, lab in ((600, C["blue"], "Fuel \\$600/t"), (681, C["orange"], "Fuel plus carbon, \\$681/t")):
        cost = (C_ + p * a * T ** 2 / 2) / T
        ax.plot(T, cost, color=col, ls="-" if p == 600 else "--", label=lab)
        ts = np.sqrt(2 * C_ / (p * a)); ax.plot(ts, (C_ + p * a * ts ** 2 / 2) / ts, "o", color=col)
        off = -70 if p == 600 else 45
        ax.text(ts, (C_ + p * a * ts ** 2 / 2) / ts + off, f"T* = {ts:.0f} days", ha="center", fontsize=7.5, color=col)
    ax.set_ylim(0, 1000)
    ax.set_xlabel("Interval between cleans (days)"); ax.set_ylabel("Average cost per day (\\$)")
    ax.set_title("Kamsarmax: cleaning cost plus fouling penalty, per day of the cycle")
    ax.legend(frameon=False)
    save(fig, "f6_1_tstar")


def f6_2_idle_cost():
    """Cormorant after the Santos idle period: excess fuel until the June docking, and the counterfactual."""
    num = load_numbers()
    step = -num["c4_indicators"]["idle"]["diff"] / 100   # speed loss step as fraction
    n_ = num.get("c1_n_laden", 3.2)
    pinc = (1 / (1 - step)) ** n_ - 1
    n = clean()
    g = n[(n.vessel == "Cormorant") & (n.report_utc >= "2025-02-03") & (n.report_utc < "2025-06-10")].copy()
    g["excess"] = g.me_foc_mt * pinc / (1 + pinc)
    g = g.sort_values("report_utc")
    cum = g.excess.cumsum()
    fig, ax = plt.subplots(figsize=(5.8, 3.2))
    ax.plot(g.report_utc, cum, color=C["red"], label="Excess fuel from the idle-period step, as it happened")
    first_call = pd.Timestamp("2025-02-03")
    ax.axhline(0, color=C["grey"], lw=0.6)
    ax.set_ylabel("Cumulative excess fuel (t)")
    ax.set_title("Cormorant: what the Santos idle period cost before the June docking")
    ax.legend(frameon=False, loc="upper left")
    fig.autofmt_xdate()
    save(fig, "f6_2_idle_cost")
    tot = float(cum.iloc[-1])
    put("c6_idle_pinc_pct", round(pinc * 100, 1)); put("c6_idle_excess_t", round(tot)); put("c6_idle_excess_usd", round(tot * 600, -2))
    put("c6_idle_days", int((pd.Timestamp("2025-06-10") - first_call).days))
    put("c6_idle_sea_days", round(float(g.steaming_hours.sum() / 24), 1))
    put("c6_idle_perday", round(tot / (g.steaming_hours.sum() / 24), 2))


def f6_3_dashboard():
    import statsmodels.formula.api as smf
    from fig_ch5 import prep
    fig, axs = plt.subplots(3, 1, figsize=(6.4, 5.2), sharex=True)
    for ax, v in zip(axs, ("Cormorant", "Petrel", "Fulmar")):
        d = prep(v, 2.5)
        d["ln_v"] = np.log(d.v_cur)
        base = d[d.report_utc < "2023-07-01"]
        m = smf.ols("ln_v ~ ln_foc + ln_disp + hs_head + wind_head", data=base).fit()
        d["res"] = (d.ln_v - m.predict(d)) * 100
        mm = d.set_index("report_utc").res.resample("MS").mean()
        ax.bar(mm.index, mm.values, width=25, color=np.where(mm.values < -2, C["red"], "#b4c7dc"))
        ax.axhline(0, color=C["grey"], lw=0.6); ax.axhline(-2, color=C["red"], lw=0.6, ls=":")
        ax.set_ylabel("%"); ax.set_title(f"{v}: speed at fuel, against its first-half-2023 baseline", fontsize=8)
        mark_events(ax, v, labels=False)
        ax.set_ylim(-7, 4)
    fig.suptitle("Fleet view: fuel-based speed residual by month (dark red bars: below -2%)", fontsize=9)
    save(fig, "f6_3_dashboard")


def f6_4_speed():
    """Optimal laden speed for Cormorant on a 5,700 nm voyage: time value against fuel and carbon."""
    fit = h.ref_fit(); k, n_ = fit.loc[("Cormorant", "LADEN"), ["k", "n"]]
    D, tce = 5700, 16000
    v = np.linspace(8.0, 14, 300)
    days = D / v / 24
    fuel = (k * v ** n_ * 24 * 170 / 1e6 + 2.2) * days
    fig, ax = plt.subplots(figsize=(5.8, 3.3))
    res = []
    for price, scope, col, ls in ((560, 0.0, C["blue"], "-"), (560, 0.5, C["blue"], "--"), (800, 0.0, C["orange"], "-"), (800, 0.5, C["orange"], "--")):
        carbon = 3.114 * 80 * EUR_USD * scope
        cost = days * tce + fuel * (price + carbon)
        i = np.argmin(cost)
        ax.plot(v, cost / 1000, color=col, ls=ls, label=f"\\${price}/t, EU scope {scope:.0%}")
        ax.plot(v[i], cost[i] / 1000, "o", color=col, ms=4)
        res.append(dict(price=price, scope=scope, v_opt=round(float(v[i]), 2), days=round(float(days[i]), 1), fuel_t=round(float(fuel[i])), cost=round(float(cost[i]))))
    ax.set_xlabel("Laden speed through water (knots)"); ax.set_ylabel("Voyage cost (\\$000)")
    ax.set_title("Cormorant, 5,700 nm laden, time valued at \\$16,000/day")
    ax.legend(frameon=False, fontsize=7.3)
    save(fig, "f6_4_speed")
    put("c6_speed", res)


def f6_5_decision():
    fig, ax = plt.subplots(figsize=(6.4, 3.4)); ax.axis("off")
    def box(x, y, t, w=0.26, hh=0.15, fc="#eef3f8"):
        ax.add_patch(FancyBboxPatch((x - w / 2, y - hh / 2), w, hh, boxstyle="round,pad=0.01", fc=fc, ec=C["blue"]))
        ax.text(x, y, t, ha="center", va="center", fontsize=7)
    def arr(a, b, t=""):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=8, color=C["grey"]))
        if t:
            horiz = abs(a[1] - b[1]) < 1e-9
            if horiz:
                ax.text((a[0] + b[0]) / 2, a[1] + 0.025, t, fontsize=6.8, color="#555555", ha="center", va="bottom")
            else:
                ax.text(a[0] + 0.012, (a[1] + b[1]) / 2, t, fontsize=6.8, color="#555555", ha="left", va="center")
    box(0.15, 0.85, "Alarm: speed or power\nresidual beyond threshold")
    box(0.15, 0.6, "Rule out sensors and\nweather (log, torque, waves)")
    box(0.15, 0.35, "Inspect hull and propeller\n(diver or ROV report)")
    box(0.5, 0.35, "Penalty x days to next\nopportunity > cost?")
    box(0.5, 0.1, "Monitor; re-check\nat next port", fc="#f4f4f4")
    box(0.85, 0.35, "Where is cleaning\nallowed, with capture?")
    box(0.85, 0.6, "Who pays? Charter terms,\nhull fouling clause")
    box(0.85, 0.85, "Clean and/or polish;\nrecord in BFRB; verify effect", fc="#e9f2e4")
    arr((0.15, 0.775), (0.15, 0.675)); arr((0.15, 0.525), (0.15, 0.425), "fouling likely")
    arr((0.28, 0.35), (0.37, 0.35)); arr((0.5, 0.275), (0.5, 0.175), "no")
    arr((0.63, 0.35), (0.72, 0.35), "yes"); arr((0.85, 0.425), (0.85, 0.525)); arr((0.85, 0.675), (0.85, 0.775))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.set_title("A cleaning decision, step by step", fontsize=9)
    save(fig, "f6_5_decision")


def f6_6_route():
    fig, ax = plt.subplots(figsize=(5.6, 2.6))
    ax.barh(["Great circle,\n3,250 nm"], [827.5], color=C["grey"])
    ax.barh(["Gulf Stream track,\n3,360 nm"], [397.2], color=C["light"], label="1,560 nm at 18.0 kn STW, no current")
    ax.barh(["Gulf Stream track,\n3,360 nm"], [341.9], left=[397.2], color=C["blue"], label="1,800 nm at 16.7 kn STW, +2.5 kn current")
    ax.text(835, 0, "827.5 t", va="center", fontsize=8); ax.text(747, 1, "739.1 t", va="center", fontsize=8)
    ax.set_xlabel("Fuel for the passage, same arrival time (t)"); ax.set_xlim(0, 950)
    ax.legend(frameon=False, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.32), ncol=1); ax.grid(axis="y", visible=False)
    ax.set_title("Norfolk to Rotterdam: longer, but with the current")
    save(fig, "f6_6_route")


# ---------------------------------------------------------------- Chapter 7
def claim(voy="COR-031", wind_src="log", cur_min=-0.25, speed="sog", warr=(12.5, 26.0), hire=14500, drop_first=0):
    n = clean()
    g = n[(n.voyage_id == voy) & n.report_type.isin(["NOON", "DEPARTURE", "ARRIVAL"])].sort_values("report_utc")
    D, T = g.distance_og_nm.sum(), g.steaming_hours.sum()
    s = g[g.report_type.eq("NOON")].iloc[drop_first:]
    if wind_src == "log":
        gw = s[(s.wind_bf_rep <= 4) & (s.wave_m_rep <= 1.25)]
    else:
        gw = s[(s.hc_wind_kn <= 16) & (s.hc_wave_m <= 1.25)]
    if cur_min is not None:
        gw = gw[gw.hc_current_kn >= cur_min]
    hrs = gw.steaming_hours.sum()
    if len(gw) == 0:
        # No good-weather days: the method cannot be applied (Exercise 7.6, voyage COR-029).
        # Report that, rather than a time lost of zero.
        return dict(D=round(D, 1), T=round(T, 1), gw_days=0, gw_hours=0.0, v_gw=None, f_gw=None,
                    lost_h=None, lost_usd=None, over=None, save=None)
    if speed == "sog":
        vgw = gw.distance_og_nm.sum() / hrs
    elif speed == "stw":
        vgw = (gw.speed_tw_kn * gw.steaming_hours).sum() / hrs
    else:  # SOG minus current
        vgw = ((gw.speed_og_kn - gw.hc_current_kn) * gw.steaming_hours).sum() / hrs
    fgw = gw.me_foc_mt.sum() / hrs * 24
    vall = warr[0] - 0.5
    lost = max(0.0, D / vgw - D / vall)
    lo, hi = warr[1] * 0.95, warr[1] * 1.05
    return dict(D=round(D, 1), T=round(T, 1), gw_days=len(gw), gw_hours=round(hrs, 1), v_gw=round(vgw, 2), f_gw=round(fgw, 2),
                lost_h=round(lost, 1), lost_usd=round(lost * hire / 24), over=max(0, fgw - hi), save=max(0, lo - fgw))


def f7_1_voyage():
    n = clean()
    g = n[(n.voyage_id == "COR-031") & n.report_type.eq("NOON")].sort_values("report_utc")
    fig, axs = plt.subplots(3, 1, figsize=(6.4, 5.4), sharex=True)
    gw = (g.wind_bf_rep <= 4) & (g.wave_m_rep <= 1.25) & (g.hc_current_kn >= -0.25)
    for ax in axs:
        for d_ in g.report_utc[gw]:
            ax.axvspan(d_ - pd.Timedelta(hours=12), d_ + pd.Timedelta(hours=12), color=C["green"], alpha=0.15, lw=0)
    axs[0].step(g.report_utc, g.wind_bf_rep, where="mid", color=C["blue"], label="Deck log Beaufort")
    axs[0].axhline(4, color=C["red"], ls=":", lw=0.8); axs[0].set_ylabel("Deck-log\nBeaufort force")
    axs[0].set_ylim(2.5, 5.5); axs[0].set_yticks([3, 4, 5])
    axs[1].plot(g.report_utc, g.wave_m_rep, "o-", ms=2.5, color=C["blue"], lw=0.8, label="Deck log wave (m)")
    axs[1].plot(g.report_utc, g.hc_wave_m, "--", color=C["orange"], lw=0.9, label="Hindcast significant wave height")
    axs[1].axhline(1.25, color=C["red"], ls=":", lw=0.8); axs[1].set_ylabel("Wave height (m)")
    axs[1].set_ylim(0.3, 3.6); axs[1].legend(frameon=False, fontsize=7, loc="upper left", ncol=2)
    axs[2].plot(g.report_utc, g.speed_og_kn, "o-", ms=2.5, lw=0.8, color=C["green"], label="SOG")
    axs[2].set_ylabel("SOG (knots)")
    lo, hi = g.speed_og_kn.min(), g.speed_og_kn.max(); axs[2].set_ylim(lo - 0.3, hi + 0.9)
    tw = axs[2].twinx(); tw.plot(g.report_utc, g.hc_current_kn, "--", lw=0.8, color=C["grey"], label="Hindcast current along track (right axis)")
    tw.axhline(-0.25, color=C["red"], ls=":", lw=0.8); tw.set_ylabel("Current (kn)"); tw.grid(False)
    cmin, cmax = g.hc_current_kn.min(), g.hc_current_kn.max(); tw.set_ylim(cmin - 0.2, cmax + (cmax - cmin) * 0.6)
    h1, l1 = axs[2].get_legend_handles_labels(); h2, l2 = tw.get_legend_handles_labels()
    axs[2].legend(h1 + h2, ["SOG (left axis)"] + l2, frameon=False, fontsize=7, loc="upper left", ncol=2)
    axs[0].set_title("Cormorant, voyage COR-031, Santos to Qingdao laden, 2025 (good-weather days shaded)", fontsize=9)
    save(fig, "f7_1_voyage")


def f7_2_log_vs_hindcast():
    n = clean(); n = n[n.report_type.eq("NOON")]
    fig, ax = plt.subplots(figsize=(5.4, 3.3))
    jit = np.random.default_rng(1).uniform(-0.18, 0.18, len(n))
    ax.plot(n.hc_wind_kn, n.wind_bf_rep + jit, ".", ms=2, alpha=0.25, color=C["blue"])
    edges = [1, 4, 7, 11, 17, 22, 28, 34, 41, 48]
    for b, (lo, hi) in enumerate(zip(edges[:-1], edges[1:]), start=1):
        ax.plot([lo, hi], [b, b], color="k", lw=1.2)
    ax.set_xlabel("Hindcast true wind (knots)"); ax.set_ylabel("Deck log Beaufort (jittered)")
    ax.set_title("Deck log against hindcast: black bars show the Beaufort definition")
    ax.set_xlim(0, 50)
    save(fig, "f7_2_log_vs_hindcast")
    exact = ((n.wind_bf_rep - n.hc_wind_kn.apply(lambda w: int(np.searchsorted(edges, w, side="right")))).abs() == 0).mean()
    within1 = ((n.wind_bf_rep - n.hc_wind_kn.apply(lambda w: int(np.searchsorted(edges, w, side="right")))).abs() <= 1).mean()
    put("c7_bf_exact", round(exact * 100)); put("c7_bf_within1", round(within1 * 100))


def f7_3_claim_and_sensitivity():
    base = claim()
    prev = claim("COR-023")
    winter = claim("COR-029")
    put("c7_claim", base); put("c7_claim_prev", prev); put("c7_claim_winter", winter)
    alts = [("Base case: deck logs, SOG; currents\nmore adverse than \u22120.25 kn excluded", base),
            ("Hindcast wind and waves\nin place of deck logs", claim(wind_src="hc")),
            ("No current criterion", claim(cur_min=None)),
            ("Any adverse current excluded", claim(cur_min=0.0)),
            ("All current removed\n(SOG minus hindcast current)", claim(speed="corr")),
            ("Speed through water\nfrom the log", claim(speed="stw")),
            ("First two sea days excluded", claim(drop_first=2))]
    put("c7_alts", [(a.replace("\n", " "), b) for a, b in alts])
    fig, ax = plt.subplots(figsize=(6.2, 3.3))
    y = np.arange(len(alts))[::-1]
    vals = [b["lost_h"] for _, b in alts]
    ax.barh(y, vals, color=[C["blue"]] + [C["light"]] * (len(alts) - 1))
    for yi, (lab, b) in zip(y, alts):
        ax.text(b["lost_h"] + 0.4, yi, f"{b['lost_h']:.1f} h ({b['gw_days']} days, {b['v_gw']:.2f} kn)", va="center", fontsize=7)
    ax.set_yticks(y); ax.set_yticklabels([a for a, _ in alts], fontsize=7)
    ax.set_xlabel("Time lost under the good-weather method (hours)"); ax.set_xlim(0, max(vals) * 1.6)
    ax.set_title("COR-031 claim: how much each analysis choice moves the answer"); ax.grid(axis="y", visible=False)
    save(fig, "f7_3_sensitivity")


def f7_4_margins():
    fig, ax = plt.subplots(figsize=(6.0, 2.4))
    ax.axvspan(24.7, 27.3, color=C["light"], alpha=0.5, lw=0)
    for x, ls in ((24.7, ":"), (26.0, "-"), (27.3, ":")):
        ax.axvline(x, color="k", lw=1 if ls == "-" else 0.8, ls=ls)
    ax.text(26.0, 0.93, "warranted\n26.0 t/day", ha="center", va="top", fontsize=7.3, transform=ax.get_xaxis_transform(),
            bbox=dict(boxstyle="square,pad=0.2", fc="white", ec="none"))
    ax.text(24.6, 0.93, "lower limit\n24.7 t/day", ha="right", va="top", fontsize=7.3, transform=ax.get_xaxis_transform())
    ax.text(27.4, 0.93, "upper limit\n27.3 t/day", ha="left", va="top", fontsize=7.3, transform=ax.get_xaxis_transform())
    ax.text(26.0, 0.30, "no claim,\nno credit", fontsize=7.5, ha="center", va="center", transform=ax.get_xaxis_transform(),
            bbox=dict(boxstyle="square,pad=0.25", fc="white", ec="none"))
    ax.text(22.9, 0.30, "saving credited\nbelow the lower limit", fontsize=7.5, ha="center", va="center", color=C["green"],
            transform=ax.get_xaxis_transform())
    ax.text(29.1, 0.30, "over-consumption\nclaimed above the\nupper limit", fontsize=7.5, ha="center", va="center", color=C["red"],
            transform=ax.get_xaxis_transform())
    ax.set_xlim(21.5, 30.5); ax.set_yticks([]); ax.set_xlabel("Good-weather consumption (t/day)")
    ax.spines["left"].set_visible(False)
    ax.grid(False)
    save(fig, "f7_4_margins")


# ---------------------------------------------------------------- Chapter 8
def f8_1_cii():
    t = h.cii_table(h.totals_noon())
    t = t[t.year <= 2025]
    put("c8_cii", t.round(3).to_dict(orient="records"))
    p = h.CII_PARAMS["Bulk carrier"]; dwt = par.at["Cormorant", "dwt"]
    aer25 = float(t[(t.vessel == "Cormorant") & (t.year == 2025)].aer.iloc[0])
    years = list(range(2023, 2031))
    fig, ax = plt.subplots(figsize=(6.2, 3.4))
    d = p["d"]
    req = np.array([p["a"] * dwt ** -p["c"] * (1 - h.Z_FACTOR[y] / 100) for y in years])
    bands = [(0, d[0], "A"), (d[0], d[1], "B"), (d[1], d[2], "C"), (d[2], d[3], "D"), (d[3], 1.5, "E")]
    cols = ["#d9ead3", "#eaf2e1", "#fff2cc", "#fce5cd", "#f4cccc"]
    for (lo, hi, lab), col in zip(bands, cols):
        ax.fill_between(years, req * lo, req * min(hi, 1.45), color=col, lw=0)
        ymid = req[-1] * (max(lo, 0.8) + min(hi, 1.3)) / 2
        ax.text(2030.15, ymid, lab, fontsize=8, va="center")
    c = t[t.vessel == "Cormorant"]
    ax.plot(c.year, c.aer, "o-", color=C["blue"], label="Cormorant attained AER")
    ax.plot(years[2:], [aer25] * len(years[2:]), "--", color=C["blue"], lw=0.9, label="Held at 2025 level")
    ax.set_xlim(2022.7, 2030.6); ax.set_ylim(req[-1] * 0.8, req[0] * 1.3)
    ax.set_ylabel("AER (gCO$_2$/dwt-nm)"); ax.set_title("Cormorant CII: attained AER against tightening rating bands")
    ax.legend(frameon=False, loc="upper left")
    save(fig, "f8_1_cii")
    proj = []
    for y, r in zip(years, req):
        ratio = aer25 / r
        proj.append(dict(year=y, required=round(float(r), 3), ratio=round(ratio, 3), rating="ABCDE"[int(np.searchsorted(d, ratio))]))
    put("c8_cii_proj", proj)
    # reduction needed to stay C in 2030
    put("c8_cii_cut_2030", round((1 - d[2] * req[-1] / aer25) * 100, 1))


def f8_2_fueleu():
    years = [2025, 2030, 2035, 2040, 2045, 2050, 2051]
    lim = [91.16 * (1 - r) for r in (0.02, 0.06, 0.145, 0.31, 0.62, 0.80, 0.80)]   # Regulation (EU) 2023/1805, Art. 4(2)
    fig, ax = plt.subplots(figsize=(5.8, 3.2))
    ax.step(years, lim, where="post", color=C["blue"], label="FuelEU limit")
    ax.axhline(91.16, color=C["grey"], ls=":", lw=0.8); ax.text(2025.2, 93.2, "reference 91.16", fontsize=7, va="bottom")
    for val, lab, col in ((91.6, "VLSFO (Ch. 8 example)", C["red"]), (70.2, "B30 UCOME blend (Ch. 8 example)", C["orange"])):
        ax.axhline(val, color=col, lw=0.9, ls="--"); ax.text(2041, val - 4.5, lab, fontsize=7, color=col)
    ax.set_xlim(2025, 2051); ax.set_ylim(0, 102)
    ax.set_ylabel("gCO$_2$e/MJ, well to wake"); ax.set_title("FuelEU Maritime GHG intensity limits")
    save(fig, "f8_2_fueleu")


WTW = {"VLSFO": 91.6, "MGO": 90.8}
LCV = {"VLSFO": 41.0, "MGO": 42.7}
CFX = {"VLSFO": 3.114, "MGO": 3.206}


def f8_3_three_ships_2025():
    n = h.totals_noon()
    n = n[n.report_utc.dt.year == 2025]
    rows = []
    for v, g in n.groupby("vessel"):
        sc = g.eu_scope_pct / 100
        fuel_me = g.me_foc_mt * sc; fuel_ae = (g.ae_foc_mt + g.blr_foc_mt) * sc
        co2 = (fuel_me * g.me_fuel.map(CFX) + fuel_ae * g.ae_fuel.map(CFX)).sum()
        e_mj = ((fuel_me * g.me_fuel.map(LCV) + fuel_ae * g.ae_fuel.map(LCV)) * 1000).sum()
        ghg = (((fuel_me * g.me_fuel.map(LCV) * g.me_fuel.map(WTW)) + (fuel_ae * g.ae_fuel.map(LCV) * g.ae_fuel.map(WTW))) * 1000).sum() / e_mj
        cb = (91.16 * 0.98 - ghg) * e_mj   # 2025 to 2029 target, 89.3368
        pen = abs(min(cb, 0)) / (ghg * 41000) * 2400
        rows.append(dict(vessel=v, co2_scope_t=round(co2), ets_2025_eur=round(co2 * 0.7 * 80), ets_100_eur=round(co2 * 80),
                         ghgie=round(ghg, 2), cb_t=round(cb / 1e6), fueleu_pen_eur=round(pen)))
    t = pd.DataFrame(rows)
    put("c8_three", t.to_dict(orient="records"))
    t = t.set_index("vessel").loc[["Cormorant", "Petrel", "Fulmar"]].reset_index()
    fig, ax = plt.subplots(figsize=(5.8, 3.0))
    x = np.arange(len(t))
    ax.bar(x - 0.2, t.ets_100_eur / 1000, 0.4, color=C["blue"], label="EU ETS at 100% surrender, \u20ac80/EUA")
    ax.bar(x + 0.2, t.fueleu_pen_eur / 1000, 0.4, color=C["orange"], label="FuelEU penalty if not pooled")
    ax.set_xticks(x); ax.set_xticklabels(t.vessel); ax.set_ylabel("\u20ac thousand")
    ax.set_title("2025 trading pattern priced at 2026 rules (synthetic fleet)")
    ax.set_ylim(0, ax.get_ylim()[1] * 1.22); ax.legend(frameon=False, loc="upper left")
    save(fig, "f8_3_three_ships")


def f8_4_calendar():
    ev = [("2026-12-31", "Reporting year ends"), ("2027-01-31", "FuelEU report to verifier"), ("2027-03-31", "MRV report verified;\nFuelEU balance recorded;\nIMO DCS data\nreported to flag State"),
          ("2027-04-30", "FuelEU pooling\nand banking recorded"), ("2027-06-30", "FuelEU DoC;\npenalties paid"),
          ("2027-09-30", "EUAs surrendered\nfor 2026")]
    fig, ax = plt.subplots(figsize=(6.4, 2.6))
    ds = [pd.Timestamp(d) for d, _ in ev]
    ax.plot([ds[0] - pd.Timedelta(days=20), ds[-1] + pd.Timedelta(days=20)], [0, 0], color="k", lw=1)
    for i, (d_, (_, t_)) in enumerate(zip(ds, ev)):
        up = i % 2 == 0
        yy = 0.28 if up else -0.28
        ax.plot([d_, d_], [0, yy], color=C["grey"], lw=0.7); ax.plot(d_, 0, "o", color=C["blue"], ms=4, zorder=3)
        ax.text(d_, yy + (0.04 if up else -0.04), f"{d_:%d %b %Y}\n{t_}", ha="center", va="bottom" if up else "top",
                fontsize=6.6, linespacing=1.3)
    ax.set_ylim(-1.15, 1.15); ax.axis("off")
    ax.set_title("Compliance calendar for the 2026 reporting year", fontsize=9)
    save(fig, "f8_4_calendar")


def f8_5_eexi():
    fit = h.ref_fit(); k, n_ = fit.loc[("Cormorant", "LADEN"), ["k", "n"]]
    v = np.linspace(9, 15.5, 100)
    lim = 7500.0
    fig, ax = plt.subplots(figsize=(5.8, 3.3))
    for F, col, lab in ((1.0, C["blue"], "Clean hull"), (1.10, C["red"], "Fouled: 10% more power")):
        ax.plot(v, F * k * v ** n_, color=col, ls="-" if F == 1.0 else "--", label=lab)
        vmax = (lim / (F * k)) ** (1 / n_)
        ax.plot(vmax, lim, "o", color=col); ax.annotate(f"{vmax:.2f} kn", (vmax, lim), xytext=(14.5, lim - (1900 if F == 1 else 3100)), ha="center", fontsize=7.5, color=col, arrowprops=dict(arrowstyle="-", color=col, lw=0.6), bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none"))
        put(f"c8_eexi_vmax_{int(F*100)}", round(float(vmax), 2))
    ax.axhline(lim, color="k", ls="--", lw=0.9); ax.text(9.1, lim + 300, "Limited power 7,500 kW", fontsize=7.5)
    ax.axhline(11500, color=C["grey"], ls=":", lw=0.9); ax.text(9.1, 11500 - 900, "Unlimited MCR 11,500 kW", fontsize=7.5, color=C["grey"])
    ax.set_xlabel("Laden speed through water (knots)"); ax.set_ylabel("Shaft power (kW)")
    ax.set_title("A power limit caps speed, and fouling lowers the cap"); ax.legend(frameon=False, loc="upper left")
    save(fig, "f8_5_eexi")


if __name__ == "__main__":
    for f in [f6_1_tstar, f6_2_idle_cost, f6_3_dashboard, f6_4_speed, f6_5_decision, f6_6_route, f7_1_voyage,
              f7_2_log_vs_hindcast, f7_3_claim_and_sensitivity, f7_4_margins, f8_1_cii, f8_2_fueleu, f8_3_three_ships_2025,
              f8_4_calendar, f8_5_eexi]:
        f(); print("done", f.__name__)
