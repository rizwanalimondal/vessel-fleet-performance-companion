"""Figures and numbers for Chapter 5."""
import statsmodels.formula.api as smf

from common import *

par = h.particulars()


def prep(vessel, max_wave=3.0):
    d = h.add_displacement(clean())
    d = d[(d.vessel == vessel) & d.report_type.eq("NOON") & d.steaming_hours.between(22.5, 25.5)].copy()
    t = (d.draft_fwd_m + d.draft_aft_m) / 2
    hmin = np.maximum(3 * np.sqrt(par.loc[vessel, "beam_m"] * t), 2.75 * (d.speed_tw_kn * KN) ** 2 / 9.81)
    d = d[(d.water_depth_m > hmin) & (d.hc_wave_m <= max_wave)].sort_values("report_utc")
    d["months"] = (d.report_utc - pd.Timestamp("2023-01-01")).dt.days / 30.44
    d["foc_h"] = d.me_foc_mt / d.steaming_hours * d.lcv_mj_kg / 41.0
    d["ln_foc"] = np.log(d.foc_h)
    d["v_log"] = d.speed_tw_kn
    d["v_cur"] = d.speed_og_kn - d.hc_current_kn
    d["ln_disp"] = np.log(d.disp_t)
    cosd = np.cos(np.radians(d.hc_wave_dir_deg))
    d["hs_head"] = d.hc_wave_m ** 2 * (0.1 + 0.9 * (1 + cosd) / 2)
    d["wind_head"] = d.hc_wind_kn * cosd
    if d.shaft_power_kw.notna().any():
        d["ln_p"] = np.log(d.shaft_power_kw)
    return d


def truth_ln_f(vessel):
    t = truth_daily(); t = t[t.vessel == vessel]
    return t.set_index("date").F


def f5_1_r2_trap():
    d = prep("Cormorant", 2.0)
    d["ln_v"] = np.log(d.v_cur)
    m1 = smf.ols("ln_foc ~ ln_v + ln_disp + hs_head + wind_head", data=d).fit()
    m2 = smf.ols("ln_v ~ ln_foc + ln_disp + hs_head + wind_head", data=d).fit()
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 3.3), gridspec_kw=dict(wspace=0.38))
    lad = d[d.condition == "LADEN"]
    axs[0].plot(lad.v_cur, lad.foc_h * 24, "o", ms=2, alpha=0.4, color=C["blue"])
    vv = np.linspace(lad.v_cur.quantile(0.02), lad.v_cur.quantile(0.98), 20)
    med_disp = lad.ln_disp.median(); hs0 = lad.hs_head.median(); w0 = lad.wind_head.median()
    f1 = np.exp(m1.params.Intercept + m1.params.ln_v * np.log(vv) + m1.params.ln_disp * med_disp + m1.params.hs_head * hs0 + m1.params.wind_head * w0) * 24
    ff = np.linspace(lad.foc_h.quantile(0.02), lad.foc_h.quantile(0.98), 20)
    v2 = np.exp(m2.params.Intercept + m2.params.ln_foc * np.log(ff) + m2.params.ln_disp * med_disp + m2.params.hs_head * hs0 + m2.params.wind_head * w0)
    axs[0].plot(vv, f1, color=C["orange"], lw=1.5, label=f"fuel on speed: $n$ = {m1.params.ln_v:.2f}")
    axs[0].plot(v2, ff * 24, color=C["green"], lw=1.5, ls="--", label=f"speed on fuel: $n$ = {1/m2.params.ln_foc:.2f}")
    axs[0].set_xlabel("Speed through water (knots)"); axs[0].set_ylabel("ME fuel (t/day)")
    axs[0].set_title("Cormorant laden: two regressions\non the same data", fontsize=8.5)
    axs[0].legend(frameon=False, fontsize=7)
    res = m2.resid * 100
    mm = res.groupby(d.report_utc.dt.to_period("M").dt.to_timestamp()).mean()
    axs[1].plot(mm.index, mm.values, "o-", ms=2.5, lw=0.8, color=C["blue"])
    axs[1].axhline(0, color=C["grey"], lw=0.6)
    axs[1].set_ylabel("Monthly mean speed residual (%)"); axs[1].set_title(f"$R^2$ = {m2.rsquared:.2f}, yet the residual\ncarries the hull story", fontsize=8.5)
    mark_events(axs[1], "Cormorant", labels=False)
    axs[0].tick_params(axis="x", labelrotation=0)
    save(fig, "f5_1_r2_trap")
    put("c5_r2_fuel_on_v", round(m1.rsquared, 3)); put("c5_r2_v_on_fuel", round(m2.rsquared, 3))
    put("c5_n_fuel_on_v", round(float(m1.params.ln_v), 2)); put("c5_n_v_on_fuel", round(float(1 / m2.params.ln_foc), 2))
    put("c5_r2_n", int(m1.nobs))


def f5_2_petrel_regression():
    d = prep("Petrel", 2.5)
    d["polish"] = (d.report_utc >= "2025-03-12").astype(int)
    d["clean"] = (d.report_utc >= "2025-09-20").astype(int)
    out = {}
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    for lab, col, vcol, fmt in (("STW from speed log", C["orange"], "v_log", "s--"), ("SOG minus hindcast current", C["blue"], "v_cur", "o-")):
        d["ln_v"] = np.log(d[vcol])
        m = smf.ols("ln_v ~ ln_foc + ln_disp + hs_head + wind_head", data=d).fit()
        r = m.resid.groupby(d.report_utc.dt.to_period("M").dt.to_timestamp()).mean() * 100
        ax.plot(r.index, r.values, fmt, ms=2.5, lw=0.9, color=col, mfc="white" if fmt.startswith("s") else col, label=f"Speed residual, {lab}")
        mf = smf.ols("ln_v ~ ln_foc + ln_disp + hs_head + wind_head + months + polish + clean", data=d).fit(
            cov_type="HAC", cov_kwds={"maxlags": 7})
        ci = mf.conf_int() * 100
        p = mf.params * 100
        out[vcol] = dict(n_exp=round(100 / p["ln_foc"], 2), trend=round(p["months"], 3), trend_ci=[round(ci.loc["months", 0], 3), round(ci.loc["months", 1], 3)],
                         polish=round(p["polish"], 2), polish_ci=[round(ci.loc["polish", 0], 2), round(ci.loc["polish", 1], 2)],
                         clean=round(p["clean"], 2), clean_ci=[round(ci.loc["clean", 0], 2), round(ci.loc["clean", 1], 2)],
                         resid_sd=round(float(mf.resid.std() * 100), 2), n=int(mf.nobs), r2=round(mf.rsquared, 3))
    t = truth_daily(); t = t[t.vessel == "Petrel"].set_index("date")
    ts = t.speed_loss_true_pct.resample("MS").mean()
    ax.plot(ts.index, ts.values - ts.mean(), color="k", lw=1, label="True speed loss from hull state (centred)")
    ax.axvspan(pd.Timestamp("2024-10-15"), pd.Timestamp("2025-02-10"), color=C["sand"], alpha=0.35, lw=0)
    ax.text(pd.Timestamp("2024-12-10"), 3.55, "log drifting", fontsize=6.8, ha="center")
    ax.axhline(0, color=C["grey"], lw=0.6)
    ax.set_ylabel("Speed residual (%)"); ax.set_ylim(-4, 4)
    ax.set_title("Petrel, no torque meter: the same regression with two speed sources")
    ax.legend(frameon=False, fontsize=7, loc="lower left")
    mark_events(ax, "Petrel", labels=False)
    save(fig, "f5_2_petrel_regression")
    put("c5_petrel", out)
    def step(day):
        e = pd.Timestamp(day)
        s_ = t.speed_loss_true_pct
        return round(float(s_[e + pd.Timedelta(days=1): e + pd.Timedelta(days=15)].mean() - s_[e - pd.Timedelta(days=15): e].mean()), 2)
    put("c5_petrel_true_polish", step("2025-03-12")); put("c5_petrel_true_clean", step("2025-09-20"))
    s_ = t.speed_loss_true_pct
    yrs = (s_.index - s_.index.min()).days / 30.44
    put("c5_petrel_n", int(len(d)))


def f5_3_out_of_time():
    d = prep("Cormorant", 2.5)
    d = d[d.shaft_power_kw.notna() & d.shaft_power_kw.gt(0)]
    d["ln_v"] = np.log(d.v_log)
    train = d[d.report_utc < "2023-07-01"]
    m = smf.ols("ln_v ~ ln_p + ln_disp + hs_head + wind_head", data=train).fit()
    d["res"] = (d.ln_v - m.predict(d)) * 100
    t = truth_daily(); t = t[t.vessel == "Cormorant"].set_index("date").speed_loss_true_pct
    t0 = t[:"2023-06-30"].mean()
    mm = d.set_index("report_utc").res.resample("MS").mean()
    fig, ax = plt.subplots(figsize=(6.4, 3.3))
    ax.plot(d.report_utc, d.res, ".", ms=2, alpha=0.3, color=C["light"])
    ax.plot(mm.index + pd.Timedelta(days=14), mm.values, "o-", ms=2.5, lw=0.9, color=C["blue"], label="Monthly mean residual")
    ax.plot(t.index, t - t0, color="k", lw=1, label="True change in speed loss")
    ax.axvspan(d.report_utc.min(), pd.Timestamp("2023-07-01"), color=C["light"], alpha=0.2, lw=0)
    ax.text(pd.Timestamp("2023-01-10"), 3.0, "training\nperiod", fontsize=7)
    ax.axhline(0, color=C["grey"], lw=0.6); ax.set_ylim(-8, 4.5)
    ax.set_ylabel("Speed relative to baseline model (%)")
    ax.set_title("Cormorant: train on six months, predict the next three years")
    ax.legend(frameon=False, loc="lower left")
    mark_events(ax, "Cormorant", labels=False)
    save(fig, "f5_3_out_of_time")
    put("c5_oot_n_exp", round(float(1 / m.params["ln_p"]), 2)); put("c5_oot_train_sd", round(float(m.resid.std() * 100), 2))
    late = d[(d.report_utc >= "2025-03-01") & (d.report_utc < "2025-06-10")].res.mean()
    put("c5_oot_predock_res", round(float(late), 1))
    put("c5_oot_predock_true", round(float(t["2025-03-01":"2025-06-09"].mean() - t0), 1))
    after = d[(d.report_utc >= "2025-07-01") & (d.report_utc < "2025-12-31")].res.mean()
    put("c5_oot_postdock_res", round(float(after), 1)); put("c5_oot_postdock_true", round(float(t["2025-07-01":"2025-12-31"].mean() - t0), 1))


def cusum(x, mu, k_, h_, dates, reset_after=None):
    S, s, alarm = [], 0.0, None
    for xi, mi, di in zip(x, mu, dates):
        s = max(0.0, s + (xi - mi) - k_)
        if alarm is None and s > h_:
            alarm = di
        if reset_after is not None and di >= reset_after:
            s = 0.0
        S.append(s)
    return np.array(S), alarm


def f5_4_sfoc_cusum():
    s = h.sfoc_table(clean())
    g = s[s.vessel == "Fulmar"].sort_values("report_utc").reset_index(drop=True)
    base = g[g.report_utc < "2024-01-01"]
    sd = base.sfoc_dev_pct.std()
    k_, h_ = 0.5 * sd, 5 * sd
    fixed_mu = np.full(len(g), base.sfoc_dev_pct.mean())
    S1, alarm1 = cusum(g.sfoc_dev_pct, fixed_mu, k_, h_, g.report_utc)
    # rolling baseline: mean of the 180 days ending 30 days before each report
    ser = g.set_index("report_utc").sfoc_dev_pct
    roll = ser.rolling("180D").mean().shift(1)
    mu2 = []
    for d_ in g.report_utc:
        w = ser[(ser.index >= d_ - pd.Timedelta(days=210)) & (ser.index < d_ - pd.Timedelta(days=30))]
        mu2.append(w.mean() if len(w) > 20 else base.sfoc_dev_pct.mean())
    mu2 = np.array(mu2)
    S_cal, _ = cusum(g.sfoc_dev_pct, mu2, k_, 1e9, g.report_utc)
    normal = (g.report_utc >= "2023-07-01") & (g.report_utc < "2025-07-01")
    h2 = 1.1 * S_cal[normal.values].max()
    S2, alarm2 = cusum(g.sfoc_dev_pct, mu2, k_, h2, g.report_utc, reset_after=pd.Timestamp("2025-11-20"))
    put("c5_sfoc_h2", round(float(h2), 1)); put("c5_sfoc_h2_sigma", round(float(h2 / sd), 1))
    g["S1"], g["S2"] = S1, S2
    fig, axs = plt.subplots(2, 1, figsize=(6.4, 4.4), sharex=True)
    axs[0].plot(g.report_utc, g.sfoc_dev_pct, ".", ms=2.5, color=C["green"], alpha=0.6)
    axs[0].plot(g.report_utc, g.sfoc_dev_pct.rolling(15, center=True).mean(), color=C["green"], lw=1)
    axs[0].set_ylabel("SFOC vs shop test (%)\nLCV-corrected"); axs[0].set_title("Fulmar main engine: SFOC deviation and two CUSUM designs")
    axs[0].axvspan(pd.Timestamp("2025-08-05"), pd.Timestamp("2025-11-20"), color=C["sand"], alpha=0.35, lw=0)
    axs[1].plot(g.report_utc, np.minimum(S1, 60), color=C["grey"], lw=1, ls="--", label="Fixed 2023 baseline")
    axs[1].plot(g.report_utc, np.minimum(S2, 60), color=C["blue"], lw=1, label="Rolling baseline")
    axs[1].axhline(h_, color=C["grey"], ls="--", lw=0.8)
    axs[1].axhline(h2, color=C["red"], ls="--", lw=0.8)
    for al, col in ((alarm1, C["grey"]), (alarm2, C["blue"])):
        if al is not None:
            axs[1].axvline(al, color=col, lw=0.8, ls=":")
    axs[1].set_ylabel("Upper CUSUM (capped at 60)"); axs[1].legend(frameon=False, fontsize=7, loc="upper left")
    mark_events(axs[1], "Fulmar")
    fig.autofmt_xdate()
    save(fig, "f5_4_sfoc_cusum")
    put("c5_sfoc_base_mu", round(float(base.sfoc_dev_pct.mean()), 2)); put("c5_sfoc_base_sd", round(float(sd), 2))
    put("c5_sfoc_alarm_fixed", str(alarm1.date())); put("c5_sfoc_alarm_roll", str(alarm2.date()))
    put("c5_sfoc_k", round(float(k_), 2)); put("c5_sfoc_h", round(float(h_), 2))
    yrs = (g.report_utc - g.report_utc.min()).dt.days / 365.25
    pre = g.report_utc < "2025-08-05"
    put("c5_sfoc_ageing_pct_yr", round(float(np.polyfit(yrs[pre], g.sfoc_dev_pct[pre], 1)[0]), 2))
    fault = g[(g.report_utc >= "2025-08-05") & (g.report_utc < "2025-11-20")]
    mu_f = mu2[fault.index]
    extra = (fault.me_foc_mt * (fault.sfoc_dev_pct - mu_f) / (100 + fault.sfoc_dev_pct)).sum()
    put("c5_sfoc_extra_t", round(float(extra)))
    aa = g[(g.report_utc >= alarm2) & (g.report_utc < "2025-11-20")]
    put("c5_sfoc_extra_after_alarm_t", round(float((aa.me_foc_mt * (aa.sfoc_dev_pct - mu2[aa.index]) / (100 + aa.sfoc_dev_pct)).sum())))
    put("c5_sfoc_days_alarm_to_fix", int((pd.Timestamp("2025-11-20") - alarm2).days))
    fig, ax = plt.subplots(figsize=(5.8, 3.3))
    shop = h.load("engine_shop_test"); shop = shop[shop.vessel == "Fulmar"]
    nrm = g[g.report_utc < "2025-08-05"]
    ax.plot(nrm.load * 100, nrm.sfoc_iso, ".", ms=2.5, alpha=0.4, color=C["green"], label="In service, normal")
    ax.plot(fault.load * 100, fault.sfoc_iso, "x", ms=3.5, color=C["red"], label="In service, Aug to Nov 2025")
    ax.plot(shop.load_pct, shop.sfoc_iso_g_kwh, "s-", color="k", ms=4, lw=1, label="Shop test (ISO)")
    ax.set_xlabel("Engine load (% MCR)"); ax.set_ylabel("SFOC at 42.7 MJ/kg (g/kWh)")
    ax.set_title("Fulmar: in-service SFOC against the shop test"); ax.legend(frameon=False, fontsize=7.5)
    ax.set_xlim(20, 80)
    save(fig, "f5_5_sfoc_load")
    put("c5_sfoc_load_median", round(float(nrm.load.median() * 100)))


def f5_6_cusum_sim():
    """Simulated CUSUM on residuals with sigma 2.5%: a 4% step and a 12% step."""
    rng = np.random.default_rng(7)
    x = rng.normal(0, 2.5, 60)
    fig, ax = plt.subplots(figsize=(5.8, 3.0))
    for step, col in ((4, C["blue"]), (12, C["red"])):
        y = x.copy(); y[30:] += step
        S, s = [], 0.0
        for v in y:
            s = max(0, s + v - 1.25); S.append(s)
        ax.plot(np.arange(60), S, color=col, ls="-" if step == 4 else "--", label=f"{step}% step at day 30")
    ax.axhline(10, color="k", ls="--", lw=0.8); ax.text(1, 10.8, "h = 4$\\sigma$ = 10", fontsize=7)
    ax.set_xlabel("Day"); ax.set_ylabel("Upper CUSUM, $S_d$"); ax.set_ylim(0, 60)
    ax.set_title("CUSUM with $\\sigma$ = 2.5%, k = 1.25: time to alarm depends on step size")
    ax.legend(frameon=False)
    save(fig, "f5_6_cusum_sim")


if __name__ == "__main__":
    for f in [f5_1_r2_trap, f5_2_petrel_regression, f5_3_out_of_time, f5_4_sfoc_cusum, f5_6_cusum_sim]:
        f(); print("done", f.__name__)


def f5_7_ml():
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.model_selection import train_test_split
    d = prep("Cormorant", 2.5)
    d = d[d.shaft_power_kw.notna() & d.shaft_power_kw.gt(0)].copy()
    d["ln_v"] = np.log(d.v_log); d["trim"] = d.draft_fwd_m - d.draft_aft_m
    t = truth_daily(); t = t[t.vessel == "Cormorant"].set_index("date").speed_loss_true_pct
    feats = ["ln_p", "ln_disp", "hs_head", "wind_head", "trim"]
    train = d[d.report_utc < "2023-07-01"]
    t0 = t[:"2023-06-30"].mean()
    out = {}
    # 1 regression baseline
    m = smf.ols("ln_v ~ ln_p + ln_disp + hs_head + wind_head + trim", data=train).fit()
    d["r_ols"] = (d.ln_v - m.predict(d)) * 100
    # 2 GBM baseline, time split, no time feature, monotone in power
    g = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_depth=3, min_samples_leaf=15,
                                      monotonic_cst=[1, -1, -1, -1, 0], random_state=0)
    g.fit(train[feats], train.ln_v)
    d["r_gbm"] = (d.ln_v - g.predict(d[feats])) * 100
    # 3 GBM with time feature, random split over all data
    f2 = feats + ["months"]
    tr, te = train_test_split(d, test_size=0.25, random_state=0)
    g2 = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_depth=3, min_samples_leaf=15, random_state=0)
    g2.fit(tr[f2], tr.ln_v)
    d["r_leak"] = (d.ln_v - g2.predict(d[f2])) * 100
    r2_te = 1 - ((te.ln_v - g2.predict(te[f2])) ** 2).sum() / ((te.ln_v - te.ln_v.mean()) ** 2).sum()
    te_rmse = float(np.sqrt(((te.ln_v - g2.predict(te[f2])) ** 2).mean()) * 100)
    tt = (t - t0)
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    for col, lab, c, fmt in (("r_ols", "Regression baseline (time split)", C["blue"], "o-"), ("r_gbm", "Boosted trees baseline (time split)", C["orange"], "s--"),
                        ("r_leak", "Boosted trees with time feature (random split)", C["grey"], "^:")):
        mm = d.set_index("report_utc")[col].resample("MS").mean()
        ax.plot(mm.index + pd.Timedelta(days=14), mm.values, fmt, ms=2.6, lw=0.9, color=c, label=lab)
        tm = tt.resample("MS").mean().reindex(mm.index)
        ok = mm.notna() & tm.notna()
        out[col] = dict(corr=round(float(np.corrcoef(mm[ok], tm[ok])[0, 1]), 2), rmse=round(float(np.sqrt(((mm[ok] - tm[ok]) ** 2).mean())), 2),
                        sd_daily=round(float(d[col].std()), 2))
    ax.plot(tt.index, tt.values, color="k", lw=1, label="True change in speed loss")
    ax.axhline(0, color=C["grey"], lw=0.6); ax.set_ylim(-5, 4)
    ax.set_ylabel("Speed relative to baseline (%)")
    ax.set_title("Cormorant: three baselines applied to three and a half years")
    ax.legend(frameon=False, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2)
    mark_events(ax, "Cormorant", labels=False)
    save(fig, "f5_7_ml")
    out["leak_test_r2"] = round(float(r2_te), 3); out["leak_test_rmse"] = round(te_rmse, 2)
    out["gbm_train_rmse"] = round(float(np.sqrt(((train.ln_v - g.predict(train[feats])) ** 2).mean()) * 100), 2)
    out["ols_train_rmse"] = round(float(m.resid.std() * 100), 2)
    put("c5_ml", out)
    print(out)
