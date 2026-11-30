"""Figures and numbers for Chapters 3 and 4."""
from common import *

par = h.particulars()
RNG = np.random.default_rng(19030)


def block_boot_mean(x, block=7, n=2000):
    x = np.asarray(x, float)
    if len(x) < block * 2:
        block = max(1, len(x) // 3)
    nb = int(np.ceil(len(x) / block))
    starts = np.arange(0, len(x) - block + 1)
    out = []
    for _ in range(n):
        idx = np.concatenate([np.arange(s, s + block) for s in RNG.choice(starts, nb)])[: len(x)]
        out.append(x[idx].mean())
    return np.percentile(out, [2.5, 97.5])


# ---------------------------------------------------------------- Chapter 3
def f3_1_averaging():
    d = np.linspace(0, 3, 31)
    for n_ in (3,):
        pass
    fig, ax = plt.subplots(figsize=(5.6, 3.1))
    for n_, col in ((3, C["blue"]), (3.5, C["orange"])):
        exc = (((13 - d) ** n_ + (13 + d) ** n_) / 2 / 13 ** n_ - 1) * 100
        ax.plot(d, exc, color=col, label=f"$n$ = {n_}")
    ax.plot(2, ((11 ** 3 + 15 ** 3) / 2 / 13 ** 3 - 1) * 100, "o", color=C["blue"])
    ax.annotate("12 h at 11 kn + 12 h at 15 kn:\n7.1% above the curve", (2, 7.1), (0.3, 9), fontsize=7.5,
                arrowprops=dict(arrowstyle="-", color=C["grey"]))
    ax.set_xlabel("Half-day speed difference either side of a 13-knot average (knots)")
    ax.set_ylabel("Apparent excess fuel (%)")
    ax.set_title("The noon-report averaging error: always against the ship")
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 0.7))
    save(fig, "f3_1_averaging")


def qa_with_truth():
    n = noon()
    f = h.qa_flags(n)
    err = pd.read_csv(ROOT / "truth" / "injected_errors.csv")
    err = err[err.error_type != "*"] if "error_type" in err else err
    return n, f, err


def f3_2_funnel():
    n, f, _ = qa_with_truth()
    d = h.speed_loss(n[~f.any(axis=1)])
    iso = h.iso_like_filter(d)
    rows = []
    for v in ("Cormorant", "Petrel", "Fulmar"):
        a = (n.vessel == v).sum()
        b = ((n.vessel == v) & n.report_type.eq("NOON")).sum()
        c = ((n.vessel == v) & n.report_type.eq("NOON") & ~f.any(axis=1)).sum()
        e = (iso.vessel == v).sum()
        rows.append((v, a, b, c, e))
    t = pd.DataFrame(rows, columns=["vessel", "all", "noon", "qa", "ref"])
    fig, ax = plt.subplots(figsize=(6.2, 3.1))
    w = 0.2
    stages = [("all", "All reports"), ("noon", "Full sea days (NOON)"), ("qa", "Pass quality checks"),
              ("ref", "Reference conditions")]
    for i, (col, lab) in enumerate(stages):
        ax.bar(np.arange(3) + (i - 1.5) * w, t[col], w, label=lab, color=[C["grey"], C["light"], C["blue"], C["green"]][i],
               hatch=[None, None, None, "///"][i], edgecolor="white", lw=0)
    ax.set_xticks(range(3)); ax.set_xticklabels(t.vessel)
    ax.set_ylabel("Number of noon reports"); ax.set_title("From reports to usable data, January 2023 to June 2026")
    ax.legend(frameon=False, ncol=4, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.1)); ax.set_ylim(0, 1450)
    save(fig, "f3_2_funnel")
    put("c3_funnel", t.to_dict(orient="records"))
    put("c3_total_rows", int(len(n))); put("c3_total_flagged", int(f.any(axis=1).sum()))
    put("c3_flag_counts", {k: int(v) for k, v in f.sum().items()})


def f3_3_detection():
    n, f, err = qa_with_truth()
    flagged = set(n.row_id[f.any(axis=1)])
    err = err.copy()
    err["caught"] = err.row_id.isin(flagged)
    t = err.groupby("error_type").caught.agg(["size", "sum"]).sort_values("size")
    fig, ax = plt.subplots(figsize=(6.2, 3.2))
    y = np.arange(len(t))
    ax.barh(y, t["size"], color=C["light"], label="Errors present")
    ax.barh(y, t["sum"], color=C["blue"], height=0.5, label="Caught by the rule set")
    nice = {"missing_value": "Missing value", "wind_unit_ms": "Wind in m/s logged as knots", "duplicate_report": "Duplicated report",
            "condition_mistagged": "Loading condition mistagged", "distance_decimal_slip": "Distance decimal error",
            "foc_decimal_slip": "Fuel decimal error", "stuck_sensor": "Static RPM reading", "wave_decimal_slip": "Wave height decimal error",
            "sog_stw_swap": "SOG and STW interchanged", "hours_mismatch": "Hours inconsistent with distance", "power_zero": "Zero shaft power at sea"}
    ax.set_yticks(y); ax.set_yticklabels([nice.get(k, k.replace("_", " ")) for k in t.index])
    ax.set_xlabel("Number of reports"); ax.set_title("Which errors the quality rules catch (synthetic data, errors known)")
    ax.legend(frameon=False, loc="lower right"); ax.grid(axis="y", visible=False)
    save(fig, "f3_3_detection")
    put("c3_errors_total", int(len(err))); put("c3_errors_caught", int(err.caught.sum()))
    put("c3_false_flags", int(len(flagged - set(err.row_id))))
    put("c3_err_table", {k: [int(a), int(b)] for k, (a, b) in t.iterrows()})


def f3_4_rob():
    """Fuel reconciliation: ROB change plus bunkers minus reported consumption, cumulative by voyage leg."""
    n = noon().sort_values(["vessel", "report_utc"])
    b = h.load("bunker_log", parse_dates=["stem_date"])
    fig, axs = plt.subplots(3, 1, figsize=(6.2, 4.8), sharex=True)
    gaps = []
    for ax, v in zip(axs, ("Cormorant", "Petrel", "Fulmar")):
        g = n[n.vessel == v].drop_duplicates("report_utc").copy()
        cons = g.me_foc_mt + g.ae_foc_mt + g.blr_foc_mt
        bunk = b[b.vessel == v]
        g["bunkered"] = 0.0
        for _, x in bunk.iterrows():
            i = g.index[g.report_utc.dt.normalize() >= x.stem_date]
            if len(i):
                g.loc[i[0], "bunkered"] += x.bdn_qty_mt
        imb = (g.rob_mt.shift(1) + g.bunkered - cons - g.rob_mt)
        cum = imb.fillna(0).cumsum()
        ax.plot(g.report_utc, cum, color=SHIP_C[v], lw=1)
        ax.set_ylabel("tonnes"); ax.set_title(f"{v}: cumulative unexplained fuel (ROB + bunkers - consumption)", fontsize=8)
        big = imb[imb.abs() > 15]
        for i, val in big.items():
            gaps.append(dict(vessel=v, date=str(g.at[i, "report_utc"].date()), gap_t=round(float(val), 1)))
            ax.plot(g.at[i, "report_utc"], cum[i], "o", color=C["red"], ms=3)
    save(fig, "f3_4_rob")
    put("c3_rob_gaps", gaps)


def f3_5_ams_week():
    a = pd.read_csv(h.data_dir() / "ams_15min_cormorant.csv", parse_dates=["timestamp_utc"])
    w = a[(a.timestamp_utc >= "2025-10-01") & (a.timestamp_utc < "2025-10-08")]
    if (w.stw_kn < 1).sum() == 0 or w.shaft_power_kw.isna().sum() == 0:
        # pick the week with most anomalies
        a["wk"] = a.timestamp_utc.dt.to_period("W")
        bad = a.groupby("wk")[["stw_kn", "shaft_power_kw", "me_foc_kg_h"]].apply(lambda g: (g.stw_kn < 1).sum() + g.shaft_power_kw.isna().sum() + (g.me_foc_kg_h > 5000).sum())
        wk = bad.idxmax(); w = a[a.wk == wk]
    fig, axs = plt.subplots(3, 1, figsize=(6.2, 4.6), sharex=True)
    axs[0].plot(w.timestamp_utc, w.stw_kn, color=C["blue"], lw=0.8, label="STW"); axs[0].plot(w.timestamp_utc, w.sog_kn, color=C["grey"], lw=0.8, label="SOG")
    axs[0].set_ylabel("knots"); axs[0].legend(frameon=False, ncol=2, fontsize=7)
    axs[1].plot(w.timestamp_utc, w.shaft_power_kw, color=C["green"], lw=0.8); axs[1].set_ylabel("Shaft kW")
    axs[2].plot(w.timestamp_utc, w.me_foc_kg_h.clip(upper=2000), color=C["orange"], lw=0.8); axs[2].set_ylabel("ME fuel kg/h\n(clipped at 2,000)")
    axs[0].set_title("Cormorant 15-minute logger data, one week: dropouts, gaps and spikes")
    fig.autofmt_xdate()
    save(fig, "f3_5_ams_week")
    put("c3_ams_rows", int(len(a))); put("c3_ams_stw0", int((a.stw_kn < 1).sum()))
    put("c3_ams_power_nan", int(a.shaft_power_kw.isna().sum())); put("c3_ams_foc_spike", int((a.me_foc_kg_h > 5000).sum()))
    put("c3_ams_week", str(w.timestamp_utc.min().date()))


def f3_6_scatter_errors():
    n, f, err = qa_with_truth()
    g = n[(n.vessel == "Petrel") & n.report_type.eq("NOON")].copy()
    g["rate"] = g.me_foc_mt / g.steaming_hours * 24
    bad = g.row_id.isin(set(err.row_id))
    fig, ax = plt.subplots(figsize=(5.8, 3.4))
    ax.plot(g.speed_og_kn[~bad], g.rate[~bad], "o", ms=2.5, alpha=0.5, color=C["orange"], label="Reports")
    ax.plot(g.speed_og_kn[bad], g.rate[bad], "x", ms=5, color=C["red"], label="Reports with a known injected error")
    ax.set_xlabel("Speed over ground (knots)"); ax.set_ylabel("Main engine fuel (t per 24 h)")
    ax.set_title("Petrel noon reports: most errors hide inside the cloud")
    ax.legend(frameon=False); ax.set_ylim(0, 80)
    save(fig, "f3_6_scatter_errors")


# ---------------------------------------------------------------- Chapter 4
def ams_processed():
    a = pd.read_csv(h.data_dir() / "ams_15min_cormorant.csv", parse_dates=["timestamp_utc"])
    n = noon(); n = n[(n.vessel == "Cormorant") & n.report_type.eq("NOON")].copy()
    n["date"] = n.report_utc.dt.normalize()
    n = h.add_displacement(n)
    day = n.groupby("date").agg(disp_t=("disp_t", "mean"), condition=("condition", "first"), hc_wind_kn=("hc_wind_kn", "mean"),
                                hc_wave_m=("hc_wave_m", "mean"), hc_wave_dir_deg=("hc_wave_dir_deg", "mean"),
                                water_depth_m=("water_depth_m", "mean"), sea_temp_c=("sea_temp_c", "mean"),
                                mean_draft=("mean_draft", "mean"))
    a["date"] = a.timestamp_utc.dt.normalize()
    a = a.merge(day, left_on="date", right_index=True, how="left")
    steps = [("Logged 15-minute records", len(a))]
    a = a[a.stw_kn.gt(3) & a.shaft_power_kw.notna() & a.me_foc_kg_h.lt(5000) & a.disp_t.notna()]
    steps.append(("Valid signals (no dropout, gap or spike)", len(a)))
    a = a.sort_values("timestamp_utc")
    steady = (a.stw_kn.diff().abs() < 0.3) & (a.stw_kn.diff(-1).abs() < 0.3) & (a.rpm.diff().abs() < 1.5) & (a.rudder_deg.abs() < 5)
    a = a[steady]
    steps.append(("Steady (speed, RPM, rudder)", len(a)))
    a = a[a.hc_wind_kn <= 7.9 / KN]
    steps.append(("True wind 0 to 7.9 m/s", len(a)))
    hmin = np.maximum(3 * np.sqrt(par.loc["Cormorant", "beam_m"] * a.mean_draft), 2.75 * (a.stw_kn * KN) ** 2 / 9.81)
    a = a[(a.water_depth_m > hmin) & (a.sea_temp_c > 2)]
    steps.append(("Deep water, sea above 2 \u00b0C", len(a)))
    # Wind correction only, as in the default method
    a = a.rename(columns={"stw_kn": "speed_tw_kn"})
    a["vessel"] = "Cormorant"
    a = h.added_power(a, par)
    fit = h.ref_fit()
    idx = pd.MultiIndex.from_arrays([a.vessel, a.condition])
    k, n_, dr = (fit[c].reindex(idx).to_numpy() for c in ("k", "n", "disp_ref"))
    p = a.shaft_power_kw.to_numpy() - a.p_wind_kw.to_numpy()
    a["v_e"] = (p / (k * (a.disp_t.to_numpy() / dr) ** (2 / 3))) ** (1 / n_)
    a["vd"] = (a.speed_tw_kn - a.v_e) / a.v_e * 100
    lo, hi = a.vd.mean() - 3 * a.vd.std(), a.vd.mean() + 3 * a.vd.std()
    a = a[a.vd.between(lo, hi)]
    steps.append(("Outlier screen", len(a)))
    return a, steps


def f4_1_chain():
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
    fig, ax = plt.subplots(figsize=(6.6, 2.1)); ax.axis("off")
    heads = ["1. Data preparation", "2. Filtering", "3. Correction", "4. Performance value"]
    bodies = ["raw samples grouped\ninto 10-minute blocks;\nsteadiness checks",
              "reference conditions\nfor wind, depth,\nwater temperature,\ndraught and trim",
              "wind resistance\n(Annex G); true wind\nfrom relative wind\n(Annex E)",
              "expected speed from\nthe reference curve;\n$V_d$ per block;\nperiod averages"]
    w, gap = 0.2, 0.06
    for i, (hd, bd) in enumerate(zip(heads, bodies)):
        x = 0.005 + i * (w + gap)
        ax.add_patch(FancyBboxPatch((x, 0.12), w, 0.72, boxstyle="round,pad=0.008", fc="#eef3f8", ec=C["blue"]))
        ax.text(x + w / 2, 0.74, hd, ha="center", va="center", fontsize=7.6, fontweight="bold")
        ax.text(x + w / 2, 0.40, bd, ha="center", va="center", fontsize=6.8, linespacing=1.35)
        if i < 3:
            ax.add_patch(FancyArrowPatch((x + w + 0.008, 0.48), (x + w + gap - 0.008, 0.48), arrowstyle="-|>",
                                         mutation_scale=10, color=C["grey"], lw=1.2))
    ax.set_xlim(-0.012, 1.0); ax.set_ylim(0, 1)
    ax.set_title("The ISO 19030-2 default method in four stages", fontsize=9)
    save(fig, "f4_1_chain")


def f4_2_ams_funnel():
    a, steps = ams_processed()
    t = pd.DataFrame(steps, columns=["step", "n"])
    fig, ax = plt.subplots(figsize=(6.2, 2.9))
    ax.barh(t.step[::-1], t.n[::-1], color=C["blue"])
    for i, (s, v) in enumerate(zip(t.step[::-1], t.n[::-1])):
        ax.text(v + 60, i, f"{v:,}", va="center", fontsize=7.5)
    ax.set_xlabel("15-minute records"); ax.grid(axis="y", visible=False)
    ax.set_title("Cormorant, September to November 2025: data surviving each step")
    save(fig, "f4_2_ams_funnel")
    put("c4_ams_steps", steps)
    return a


def f4_3_ams_vd():
    a, _ = ams_processed()
    t = truth_daily(); t = t[(t.vessel == "Cormorant") & (t.date >= "2025-09-01") & (t.date < "2025-12-01")]
    daily = a.groupby("date").vd.mean()
    fig, ax = plt.subplots()
    ax.plot(a.timestamp_utc, a.vd, ".", ms=1.5, alpha=0.3, color=C["light"], label="15-minute blocks")
    daily = daily.reindex(pd.date_range(daily.index.min(), daily.index.max(), freq="D"))
    ax.plot(daily.index + pd.Timedelta(hours=12), daily.values, "o-", ms=2.5, lw=0.8, color=C["blue"], label="Daily mean (line broken where no data)")
    ax.plot(t.date + pd.Timedelta(hours=12), t.speed_loss_true_pct, color="k", lw=1, label="True hull state")
    ax.set_ylabel("$V_d$ (%)")
    from matplotlib.lines import Line2D
    hh, ll = ax.get_legend_handles_labels()
    hh[0] = Line2D([], [], marker="o", ls="", ms=4, color=C["light"])
    ax.legend(hh, ll, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3, fontsize=7.5)
    ax.set_xlim(pd.Timestamp("2025-08-30"), pd.Timestamp("2025-12-02"))
    ax.set_title("Cormorant after the June 2025 docking: block values, daily means and the truth")
    save(fig, "f4_3_ams_vd")
    # autocorrelation and effective sample size
    x = a.set_index("timestamp_utc").vd
    acf = [x.autocorr(l) for l in range(1, 97)]
    rho1 = acf[0]
    neff = len(x) * (1 - rho1) / (1 + rho1)
    ci = block_boot_mean(x.values, block=96)
    put("c4_ams_n", int(len(x))); put("c4_ams_mean", round(float(x.mean()), 2)); put("c4_ams_sd", round(float(x.std()), 2))
    put("c4_ams_rho1", round(float(rho1), 3)); put("c4_ams_neff", round(float(neff)))
    put("c4_ams_boot_ci", [round(float(c), 2) for c in ci])
    put("c4_ams_truth_mean", round(float(t.speed_loss_true_pct.mean()), 2))
    fig, ax = plt.subplots(figsize=(5.6, 2.9))
    ax.bar(np.arange(1, 97) / 4, acf, width=0.2, color=C["blue"])
    ax.set_xlabel("Lag (hours)"); ax.set_ylabel("Autocorrelation of $V_d$")
    ax.set_title("Consecutive blocks are far from independent")
    save(fig, "f4_5_acf")
    put("c4_ams_acf24", round(float(acf[95]), 2))


def noon_vd(vessel="Cormorant", corr=True):
    d = h.speed_loss(clean(), correct_weather=corr)
    f = h.iso_like_filter(d)
    return f[f.vessel == vessel].sort_values("report_utc")


def f4_4_long_series():
    g = noon_vd()
    t = truth_daily(); t = t[t.vessel == "Cormorant"]
    m = g.set_index("report_utc").vd if "vd" in g else g.set_index("report_utc").speed_loss_pct
    mm = m.resample("MS").mean()
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.plot(g.report_utc, g.speed_loss_pct, ".", ms=2.5, alpha=0.35, color=C["light"], label="Noon reports in reference conditions")
    ax.plot(mm.index + pd.Timedelta(days=14), mm.values, "o-", ms=3, lw=0.9, color=C["blue"], label="Monthly mean")
    ax.plot(t.date, t.speed_loss_true_pct, color="k", lw=0.9, label="True hull state")
    ax.axvspan(pd.Timestamp("2024-12-18"), pd.Timestamp("2025-02-03"), color=C["sand"], alpha=0.4, lw=0)
    ax.text(pd.Timestamp("2024-12-20"), 1.6, "idle at\nSantos", fontsize=7)
    ax.set_ylim(-10, 3)
    ax.set_ylabel("Speed loss $V_d$ (%)")
    from matplotlib.lines import Line2D
    hh, ll = ax.get_legend_handles_labels()
    hh[0] = Line2D([], [], marker="o", ls="", ms=4, color=C["light"])
    ax.legend(hh, ll, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3, fontsize=7.3)
    ax.set_title("Cormorant, three and a half years of noon-report speed loss")
    mark_events(ax, "Cormorant")
    save(fig, "f4_4_long_series")
    # Indicators with block-bootstrap CIs (blocks of 7 reports)
    def window(a, b):
        s = g[(g.report_utc >= a) & (g.report_utc < b)].speed_loss_pct.values
        return s.mean(), block_boot_mean(s), len(s)
    res = {}
    D = pd.Timedelta
    for name, ev, before, after in (("clean_2024", "2024-04-14", 90, 90), ("idle", "2024-12-18", 90, 90), ("drydock_2025", "2025-06-10", 90, 90)):
        e = pd.Timestamp(ev)
        if name == "idle":
            b0, b1 = e - D(days=before), e
            a0, a1 = pd.Timestamp("2025-02-03"), pd.Timestamp("2025-02-03") + D(days=after)
        else:
            b0, b1, a0, a1 = e - D(days=before), e, e + D(days=7), e + D(days=after)
        mb, cb, nb = window(b0, b1); ma, ca, na = window(a0, a1)
        # bootstrap the difference
        sb = g[(g.report_utc >= b0) & (g.report_utc < b1)].speed_loss_pct.values
        sa = g[(g.report_utc >= a0) & (g.report_utc < a1)].speed_loss_pct.values
        diffs = []
        for _ in range(2000):
            def bs(x, blk=5):
                nb_ = int(np.ceil(len(x) / blk)); st = RNG.integers(0, max(1, len(x) - blk + 1), nb_)
                return np.concatenate([x[s:s + blk] for s in st])[: len(x)].mean()
            diffs.append(bs(sa) - bs(sb))
        res[name] = dict(before=round(mb, 2), after=round(ma, 2), diff=round(ma - mb, 2),
                         ci=[round(float(c), 2) for c in np.percentile(diffs, [2.5, 97.5])], n_before=int(nb), n_after=int(na))
        tb = t[(t.date >= b0) & (t.date < b1)].speed_loss_true_pct.mean(); ta = t[(t.date >= a0) & (t.date < a1)].speed_loss_true_pct.mean()
        res[name]["true_diff"] = round(float(ta - tb), 2)
    # In-service: reference = first 120 days after clean, evaluation = last 120 days before idle
    r0, r1 = pd.Timestamp("2024-04-21"), pd.Timestamp("2024-08-19")
    e0, e1 = pd.Timestamp("2024-08-20"), pd.Timestamp("2024-12-18")
    rm = g[(g.report_utc >= r0) & (g.report_utc < r1)].speed_loss_pct.mean()
    em = g[(g.report_utc >= e0) & (g.report_utc < e1)].speed_loss_pct.mean()
    res["in_service_2024"] = dict(ref=round(rm, 2), eval=round(em, 2), diff=round(em - rm, 2))
    put("c4_indicators", res)
    fig, ax = plt.subplots(figsize=(5.8, 2.9))
    names = [("clean_2024", "Hull clean and polish\nApr 2024"), ("idle", "47 days idle at Santos\nDec 2024 to Feb 2025"), ("drydock_2025", "Docking and recoat\nJun 2025")]
    for i, (k_, lab) in enumerate(names):
        r = res[k_]
        ax.errorbar(i, r["diff"], yerr=[[r["diff"] - r["ci"][0]], [r["ci"][1] - r["diff"]]], fmt="o", color=C["blue"], capsize=4)
        ax.plot(i + 0.12, r["true_diff"], "D", color="k", ms=4)
    ax.axhline(0, color=C["grey"], lw=0.6)
    ax.set_xticks(range(3)); ax.set_xticklabels([n[1] for n in names], fontsize=7.5)
    ax.set_ylabel("Change in mean $V_d$ (points)")
    ax.set_title("Event effects, 90 days either side: estimate with 95% CI (circles), truth (diamonds)")
    save(fig, "f4_6_events")


if __name__ == "__main__":
    for f in [f3_1_averaging, f3_2_funnel, f3_3_detection, f3_4_rob, f3_5_ams_week, f3_6_scatter_errors,
              f4_1_chain, f4_2_ams_funnel, f4_3_ams_vd, f4_4_long_series]:
        f(); print("done", f.__name__)
