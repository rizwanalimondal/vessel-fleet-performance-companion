"""Reference helpers for the Vessel Performance Analytics labs.

Each lab asks you to build one of these ideas yourself. Later labs import the reference
version here, so a stuck exercise does not block the next lab. Only numpy and pandas are needed.
"""
from pathlib import Path

import numpy as np
import pandas as pd

KN = 0.514444
RHO_AIR, RHO_SW, G = 1.225, 1025.0, 9.81
CF = {"VLSFO": 3.114, "HFO": 3.114, "LFO": 3.151, "MGO": 3.206, "MDO": 3.206, "LNG": 2.750, "METHANOL": 1.375}
Z_FACTOR = {2023: 5.0, 2024: 7.0, 2025: 9.0, 2026: 11.0, 2027: 13.625, 2028: 16.25, 2029: 18.875, 2030: 21.5}
CII_PARAMS = {
    "Bulk carrier": dict(a=4745, c=0.622, d=(0.86, 0.94, 1.06, 1.18)),
    "Oil tanker": dict(a=5247, c=0.610, d=(0.82, 0.93, 1.08, 1.28)),
    "Container ship": dict(a=1984, c=0.489, d=(0.83, 0.94, 1.07, 1.19)),
}


def data_dir():
    for p in (Path.cwd() / "data", Path.cwd().parent / "data", Path(__file__).resolve().parent.parent / "data"):
        if (p / "noon_reports.csv").exists():
            return p
    raise FileNotFoundError("Could not find the data folder. Run from the course folder or its labs folder.")


def load(name, **kw):
    return pd.read_csv(data_dir() / f"{name}.csv", **kw)


def load_noon():
    return load("noon_reports", parse_dates=["report_utc"])


def particulars():
    return load("vessel_particulars").set_index("vessel")


def qa_flags(df):
    """Rule-based quality control. Returns a boolean frame with one column per rule."""
    f = pd.DataFrame(index=df.index)
    sea = df.report_type.eq("NOON")
    f["duplicate"] = df.duplicated(["vessel", "report_utc"], keep="first")
    f["missing"] = sea & df[["rpm", "speed_tw_kn", "me_foc_mt", "wave_m_rep"]].isna().any(axis=1)
    calc_sog = df.distance_og_nm / df.steaming_hours.replace(0, np.nan)
    f["sog_vs_distance"] = sea & ((calc_sog - df.speed_og_kn).abs() > 0.5)
    f["sog_stw_gap"] = sea & ((df.speed_og_kn - df.speed_tw_kn).abs() > 2.5)
    f["wave_range"] = sea & ((df.wave_m_rep > 14) | (df.wave_m_rep - df.hc_wave_m > 5))
    f["power_zero"] = sea & df.shaft_power_kw.eq(0)
    # Fuel per hour against the vessel's own median for its speed band catches a slipped decimal.
    rate = df.me_foc_mt / df.steaming_hours.replace(0, np.nan)
    med = df.vessel.map(rate[sea].groupby(df.vessel[sea]).median())
    f["foc_range"] = sea & ((rate < 0.4 * med) | (rate > 2.0 * med))
    # Condition against draft
    mean_draft = (df.draft_fwd_m + df.draft_aft_m) / 2
    split = mean_draft.groupby(df.vessel).transform(lambda s: (s.quantile(0.05) + s.quantile(0.95)) / 2)
    tagged = np.where(mean_draft > split, "LADEN", "BALLAST")
    f["condition_vs_draft"] = sea & (df.condition != tagged) & (df.vessel != "Fulmar")
    # Stuck sensors: the same value on 4 or more consecutive sea reports.
    stuck = pd.Series(False, index=df.index)
    for _, g in df[sea].groupby("vessel"):
        run = (g.rpm != g.rpm.shift()).cumsum()
        size = g.groupby(run).rpm.transform("size")
        stuck.loc[g.index] = size >= 4
    f["stuck_rpm"] = stuck
    # Unit error: reported wind persistently far below the hindcast suggests m/s logged as knots.
    ratio = (df.wind_kn_rep / df.hc_wind_kn).where(sea)
    roll = ratio.groupby(df.vessel).transform(lambda x: x.rolling(9, center=True, min_periods=5).median())
    f["wind_unit"] = sea & (roll < 0.70)
    return f


def clean_noon(df=None):
    """Reports that pass every quality rule. For performance analysis, not for totals."""
    df = load_noon() if df is None else df.copy()
    f = qa_flags(df)
    return df[~f.any(axis=1)].copy()


def totals_noon(df=None):
    """Reports for annual totals of fuel, CO2 and distance (CII, MRV, ETS, FuelEU).

    A report removed by clean_noon takes its fuel and distance with it, so totals built on
    clean_noon fall short by several per cent. Here only duplicates are removed, and fuel and
    distance figures that the range rules show to be decimal slips are scaled by the power of ten
    that restores the ship's usual rate. A missing main-engine figure on a day at sea is estimated
    from the ship's median hourly consumption. Every other report is kept, whatever its other flags.
    """
    df = load_noon() if df is None else df.copy()
    f = qa_flags(df)
    d = df[~f.duplicate].copy()
    g = f.loc[d.index]
    hours = d.steaming_hours.replace(0, np.nan)
    rate = d.me_foc_mt / hours
    sea = d.report_type.eq("NOON")
    med = d.vessel.map(rate[sea].groupby(d.vessel[sea]).median())
    k = d.me_foc_mt.isna() & (d.steaming_hours > 0)
    d.loc[k, "me_foc_mt"] = med[k] * d.steaming_hours[k]
    k = g.foc_range
    d.loc[k, "me_foc_mt"] = d.loc[k, "me_foc_mt"] * 10.0 ** np.round(np.log10(med[k] / rate[k]))
    k = g.sog_vs_distance
    calc = d.distance_og_nm / hours
    d.loc[k, "distance_og_nm"] = d.loc[k, "distance_og_nm"] * 10.0 ** np.round(np.log10(d.speed_og_kn[k] / calc[k]))
    return d


def ref_fit():
    """Fit P = k * V^n per vessel and condition. Returns a frame with k, n and reference displacement."""
    ref = load("reference_curves")
    out = []
    for (v, c), g in ref.groupby(["vessel", "condition"]):
        n, ln_k = np.polyfit(np.log(g.speed_kn), np.log(g.power_kw), 1)
        out.append(dict(vessel=v, condition=c, k=np.exp(ln_k), n=n, disp_ref=g.displacement_t.iloc[0]))
    return pd.DataFrame(out).set_index(["vessel", "condition"])


def add_displacement(df):
    hy = load("hydrostatics")
    df = df.copy()
    df["mean_draft"] = (df.draft_fwd_m + df.draft_aft_m) / 2
    df["trim_m"] = df.draft_fwd_m - df.draft_aft_m
    df["disp_t"] = np.nan
    for v, g in df.groupby("vessel"):
        h = hy[hy.vessel == v]
        df.loc[g.index, "disp_t"] = np.interp(g.mean_draft, h.mean_draft_m, h.displacement_t)
    return df


def added_power(df, par=None):
    """Estimate wind and wave power [kW] from hindcast weather: simple wind coefficient and STAWAVE-1."""
    par = particulars() if par is None else par
    df = df.copy()
    p = par.loc[df.vessel]
    area = np.where(df.condition.eq("LADEN"), p.transverse_area_laden_m2, p.transverse_area_ballast_m2)
    vs = df.speed_tw_kn.to_numpy() * KN
    w = df.hc_wind_kn.to_numpy() * KN
    psi = np.radians(df.hc_wave_dir_deg.to_numpy(dtype=float))
    rx, ry = w * np.cos(psi) + vs, w * np.sin(psi)
    vr2, psir = rx ** 2 + ry ** 2, np.arctan2(ry, rx)
    r_wind = 0.5 * RHO_AIR * area * (0.8 * np.cos(psir) * vr2 - 0.8 * vs ** 2)
    h = df.hc_wave_m.to_numpy()
    d = 0.08 + 0.92 * ((1 + np.cos(psi)) / 2) ** 1.5
    r_wave = (1 / 16) * RHO_SW * G * h ** 2 * p.beam_m.to_numpy() * np.sqrt(p.beam_m.to_numpy() / p.l_bwl_m.to_numpy()) * d
    eta = p.propulsive_eff.to_numpy()
    df["p_wind_kw"] = r_wind * vs / eta / 1000
    df["p_wave_kw"] = r_wave * vs / eta / 1000
    return df


def speed_loss(df, correct_weather=True, power_col="shaft_power_kw"):
    """Percentage speed loss against the reference curve at corrected power and actual displacement."""
    fit = ref_fit()
    par = particulars()
    d = add_displacement(df)
    d = added_power(d, par)
    idx = pd.MultiIndex.from_arrays([d.vessel, d.condition])
    k, n, dr = (fit[c].reindex(idx).to_numpy() for c in ("k", "n", "disp_ref"))
    p = d[power_col].to_numpy(dtype=float)
    if correct_weather:
        p = p - d.p_wind_kw.to_numpy() - d.p_wave_kw.to_numpy()
    d["power_corrected_kw"] = p
    d["v_expected_kn"] = (np.clip(p, 1, None) / (k * (d.disp_t.to_numpy() / dr) ** (2 / 3))) ** (1 / n)
    d["speed_loss_pct"] = (d.speed_tw_kn - d.v_expected_kn) / d.v_expected_kn * 100
    return d


def iso_like_filter(d, max_wave=2.5, max_bf=4):
    """Reference-condition filter in the spirit of ISO 19030: steady full days, mild weather, deep water."""
    par = particulars().loc[d.vessel]
    t = (d.draft_fwd_m + d.draft_aft_m) / 2
    v = d.speed_tw_kn * KN
    h_min = np.maximum(3 * np.sqrt(par.beam_m.to_numpy() * t), 2.75 * v ** 2 / G)
    keep = (
        d.report_type.eq("NOON")
        & d.steaming_hours.between(22.5, 25.5)
        & (d.hc_wave_m <= max_wave)
        & (d.wind_bf_rep <= max_bf)
        & (d.water_depth_m > h_min)
    )
    return d[keep].copy()


def sfoc_table(df):
    """In-service SFOC normalised to 42.7 MJ/kg, with the shop-test expectation at the same load."""
    par = particulars()
    shop = load("engine_shop_test")
    d = df[df.report_type.eq("NOON") & df.shaft_power_kw.gt(0)].copy()
    d["load"] = d.shaft_power_kw / par.mcr_kw.reindex(d.vessel).to_numpy()
    d["sfoc_iso"] = d.me_foc_mt * 1e6 * (d.lcv_mj_kg / 42.7) / (d.shaft_power_kw * d.steaming_hours)
    d["sfoc_shop"] = np.nan
    for v, g in d.groupby("vessel"):
        s = shop[shop.vessel == v]
        c = np.polyfit(s.load_pct / 100, s.sfoc_iso_g_kwh, 2)
        d.loc[g.index, "sfoc_shop"] = np.polyval(c, g.load)
    d["sfoc_dev_pct"] = (d.sfoc_iso / d.sfoc_shop - 1) * 100
    return d


def cii_table(df):
    """Annual attained AER and rating per vessel. Uses DWT as capacity for the three ship types here."""
    par = particulars()
    d = df.copy()
    d["co2_t"] = d.me_foc_mt * d.me_fuel.map(CF) + (d.ae_foc_mt + d.blr_foc_mt) * d.ae_fuel.map(CF)
    d["year"] = d.report_utc.dt.year
    rows = []
    for (v, y), g in d.groupby(["vessel", "year"]):
        p = CII_PARAMS[par.at[v, "ship_type"]]
        dwt = par.at[v, "dwt"]
        req = p["a"] * dwt ** -p["c"] * (1 - Z_FACTOR[y] / 100)
        aer = g.co2_t.sum() * 1e6 / (dwt * g.distance_og_nm.sum())
        r = aer / req
        rows.append(dict(vessel=v, year=y, fuel_t=g.me_foc_mt.sum() + g.ae_foc_mt.sum() + g.blr_foc_mt.sum(), co2_t=g.co2_t.sum(), distance_nm=g.distance_og_nm.sum(),
                         aer=aer, required=req, ratio=r, rating="ABCDE"[int(np.searchsorted(p["d"], r))]))
    return pd.DataFrame(rows)


# ---- Catch-up helpers: used only if an earlier exercise was skipped ----
def ridge_fit(X, y, lam=1.0):
    mu, sd = X.mean(0), X.std(0)
    Z = (X - mu) / sd
    beta = np.linalg.solve(Z.T @ Z + lam * np.eye(Z.shape[1]), Z.T @ (y - y.mean()))
    return lambda Q: y.mean() + ((Q - mu) / sd) @ beta


def lab_fit():
    """Lab 2 result: k and n per vessel and condition."""
    return ref_fit().reset_index().rename(columns={"disp_ref": "disp"})


def lab_cor_sl():
    """Lab 3.1 result: Cormorant speed loss, filtered and weather-corrected."""
    c = clean_noon()
    return iso_like_filter(speed_loss(c[c.vessel == "Cormorant"], correct_weather=True))


def lab_trend():
    """Lab 3.3 result: laden speed-loss trend per period."""
    d = lab_cor_sl()
    L = d[d.condition == "LADEN"]
    rows = []
    for name, a, b in [("before clean", "2023-01-01", "2024-04-14"), ("clean to dock", "2024-04-16", "2025-06-10"), ("after dock", "2025-06-11", "2026-07-01")]:
        g = L[(L.report_utc >= a) & (L.report_utc < b)]
        x = (g.report_utc - g.report_utc.min()).dt.days / 365.25
        sl, i = np.polyfit(x, g.speed_loss_pct, 1)
        rows.append(dict(period=name, n=len(g), slope_pct_per_yr=sl, start=i, end=i + sl * x.max()))
    return pd.DataFrame(rows).set_index("period")
