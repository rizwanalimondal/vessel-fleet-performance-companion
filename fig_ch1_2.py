"""Figures and numbers for Chapters 1 and 2."""
import math

from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from common import *

par = h.particulars()


# ---------------------------------------------------------------- Chapter 1
def f1_1_resistance_split():
    """Friction share of Cormorant's laden resistance, from the reference curve and ITTC-57."""
    p = par.loc["Cormorant"]
    ref = h.load("reference_curves")
    r = ref[(ref.vessel == "Cormorant") & (ref.condition == "LADEN")]
    L, B, T = p.lbp_m, p.beam_m, p.design_draft_m
    vol = r.displacement_t.iloc[0] / 1.025
    S = 1.7 * L * T + vol / T            # Denny-Mumford wetted surface
    nu, k = 1.19e-6, 0.25
    rows = []
    for _, x in r.iterrows():
        V = x.speed_kn * KN
        RT = x.power_kw * 1000 * p.propulsive_eff / V
        Re = V * L / nu
        CF = 0.075 / (math.log10(Re) - 2) ** 2
        RF = 0.5 * 1025 * S * V ** 2 * CF * (1 + k)
        rows.append((x.speed_kn, RT / 1000, RF / 1000))
    d = pd.DataFrame(rows, columns=["v", "rt", "rf"])
    d["share"] = d.rf / d.rt
    fig, ax = plt.subplots(figsize=(6.2, 3.3))
    ax.bar(d.v, d.rf, width=0.6, color=C["blue"], label="Frictional, $R_F(1+k)$")
    ax.bar(d.v, d.rt - d.rf, width=0.6, bottom=d.rf, color=C["sand"], label="Everything else (wave, air, appendage, residual)")
    for _, x in d.iterrows():
        ax.text(x.v, x.rt + 15, f"{x.share:.0%}", ha="center", fontsize=7.5)
    ax.set_xlabel("Speed through water (knots)")
    ax.set_ylabel("Calm-water resistance (kN)")
    ax.set_title("Cormorant, laden: share of resistance that is friction")
    ax.legend(loc="upper left", frameon=False)
    save(fig, "f1_1_resistance_split")
    put("c1_S_m2", round(S))
    put("c1_friction_share_12", round(float(d.loc[d.v == 12, "share"].iloc[0]) * 100))
    put("c1_friction_share_16", round(float(d.loc[d.v == 16, "share"].iloc[0]) * 100))


def f1_2_schultz():
    labels = ["New antifouling", "Light slime /\nworn coating", "Heavy slime", "Small calcareous\nor weed",
              "Medium\ncalcareous", "Heavy\ncalcareous"]
    vals = [2, 11, 21, 35, 54, 86]
    fig, ax = plt.subplots(figsize=(6.2, 3.0))
    b = ax.barh(labels[::-1], vals[::-1], color=[C["light"]] * 2 + [C["blue"]] * 4)
    for rect, v in zip(b, vals[::-1]):
        ax.text(v + 1, rect.get_y() + rect.get_height() / 2, f"+{v}%", va="center", fontsize=8)
    ax.set_xlabel("Increase in shaft power at cruising speed (%)")
    ax.set_title("Fouling penalty for a naval frigate (after Schultz, 2007)")
    ax.grid(axis="y", visible=False)
    save(fig, "f1_2_schultz")


def f1_3_power_chain():
    fig, ax = plt.subplots(figsize=(6.6, 2.2))
    ax.axis("off")
    w, xs = 0.15, [0.005, 0.2125, 0.42, 0.6275, 0.835]
    boxes = ["Fuel\n46.8 t/day", "Brake power $P_B$\n(engine output)", "Shaft power $P_S$\n11,600 kW",
             "Delivered power $P_D$\n11,484 kW", "Effective power $P_E$\n7,810 kW\n($R_T V$)"]
    for txt, x in zip(boxes, xs):
        ax.add_patch(FancyBboxPatch((x, 0.48), w, 0.40, boxstyle="round,pad=0.008", fc="#eef3f8", ec=C["blue"]))
        ax.text(x + w / 2, 0.68, txt, ha="center", va="center", fontsize=7.2, linespacing=1.3)
    notes = ["SFOC 168 g/kWh\nand fuel LCV", "gearbox losses\n(none: direct drive)", "shaft losses\n$\\eta_S$ = 0.99",
             "hull and propeller\n$\\eta_D$ = 0.68"]
    for i, n_ in enumerate(notes):
        x0, x1 = xs[i] + w + 0.01, xs[i + 1] - 0.01
        ax.add_patch(FancyArrowPatch((x0, 0.68), (x1, 0.68), arrowstyle="-|>", mutation_scale=10, color=C["grey"], lw=1.2))
        ax.plot([(x0 + x1) / 2] * 2, [0.46, 0.30], color="#cccccc", lw=0.6)
        ax.text((x0 + x1) / 2, 0.27, n_, ha="center", va="top", fontsize=6.8, color="#555555", linespacing=1.3)
    ax.set_xlim(-0.012, 1.0); ax.set_ylim(0, 1)
    ax.set_title("From fuel to resistance: the Cape Enterprise on the Agulhas passage", fontsize=9)
    save(fig, "f1_3_power_chain")


def f1_4_reference_curves():
    ref = h.load("reference_curves")
    fit = h.ref_fit()
    r = ref[ref.vessel == "Cormorant"]
    fig, ax = plt.subplots()
    for cond, col in (("LADEN", C["blue"]), ("BALLAST", C["orange"])):
        g = r[r.condition == cond]
        k, n_ = fit.loc[("Cormorant", cond), ["k", "n"]]
        v = np.linspace(g.speed_kn.min() - 0.3, g.speed_kn.max() + 0.3, 50)
        src = "model test" if cond == "LADEN" else "sea trial (ISO 15016)"
        ax.plot(g.speed_kn, g.power_kw, "o", color=col, ms=4, label=f"{cond.title()} reference, {src}")
        ax.plot(v, k * v ** n_, "-", color=col, lw=1, label=f"Fit $P = kV^{{{n_:.2f}}}$")
    # Admiralty-scaled curve for an intermediate displacement
    hy = h.load("hydrostatics"); hc = hy[hy.vessel == "Cormorant"]
    disp11 = float(np.interp(11.0, hc.mean_draft_m, hc.displacement_t))
    kL, nL, dL = fit.loc[("Cormorant", "LADEN"), ["k", "n", "disp_ref"]]
    v = np.linspace(10, 16, 50)
    ax.plot(v, kL * (disp11 / dL) ** (2 / 3) * v ** nL, ":", color=C["green"], lw=1.4,
            label=f"Laden curve scaled to 11.0 m draught ({disp11:,.0f} t)")
    ax.set_xlabel("Speed through water (knots)"); ax.set_ylabel("Shaft power (kW)")
    ax.set_title("Cormorant reference curves and power-law fits")
    ax.legend(frameon=False, fontsize=7.2)
    save(fig, "f1_4_reference_curves")
    put("c1_n_laden", round(float(nL), 2))
    put("c1_n_ballast", round(float(fit.loc[("Cormorant", "BALLAST"), "n"]), 2))
    put("c1_disp11", round(disp11))
    put("c1_p_scaled_12kn_11m", round(float(kL * (disp11 / dL) ** (2 / 3) * 12 ** nL)))
    put("c1_p_laden_12kn", round(float(kL * 12 ** nL)))


def f1_5_propeller_curve():
    """Schematic propeller curves for a Kamsarmax with an 11,500 kW / 98 RPM engine."""
    mcr, nmcr = 11500, 98.0
    rr = np.linspace(70, 106, 80)
    c_clean = 9000 / 95.0 ** 3
    c_foul = 9600 / 95.0 ** 3
    fig, ax = plt.subplots()
    ax.plot(rr, mcr * (rr / nmcr) ** 3, color="k", ls="--", lw=1, label="Engine nominal propeller curve (through MCR)")
    ax.plot(rr, c_clean * rr ** 3, color=C["blue"], label="Clean hull after docking (light running)")
    ax.plot(rr, c_foul * rr ** 3, color=C["red"], ls="-.", label="Same ship 18 months later (heavier)")
    ax.plot(95, 9000, "o", color=C["blue"], ms=4); ax.plot(95, 9600, "o", color=C["red"], ms=4)
    ax.annotate("9,000 kW at 95 RPM", (95, 9000), (96.5, 7000), fontsize=7.5, arrowprops=dict(arrowstyle="-", color=C["grey"]))
    ax.annotate("9,600 kW at 95 RPM", (95, 9600), (84, 10600), fontsize=7.5, arrowprops=dict(arrowstyle="-", color=C["grey"]))
    ax.axhline(mcr, color=C["grey"], lw=0.7); ax.text(71, mcr + 150, "MCR 11,500 kW", fontsize=7, color=C["grey"])
    n_clean = (mcr / c_clean) ** (1 / 3); n_foul = (mcr / c_foul) ** (1 / 3)
    for n_, col in ((n_clean, C["blue"]), (n_foul, C["red"])):
        ax.plot(n_, mcr, "s", color=col, ms=4)
    ax.set_xlim(70, 106); ax.set_ylim(3000, 12500)
    ax.set_xlabel("Shaft speed (RPM)"); ax.set_ylabel("Shaft power (kW)")
    ax.set_title("Propeller curves: fouling eats into the light running margin")
    ax.legend(frameon=False, loc="lower right", fontsize=7.4)
    save(fig, "f1_5_propeller_curve")
    put("c1_lrm_clean_pct", round((n_clean / nmcr - 1) * 100, 1))
    put("c1_lrm_foul_pct", round((n_foul / nmcr - 1) * 100, 1))


def f1_6_speedloss_power():
    s = np.linspace(0, 6, 61)
    fig, ax = plt.subplots(figsize=(5.6, 3.2))
    for n_, col, ls in ((3, C["blue"], "-"), (3.5, C["orange"], "--"), (4, C["red"], "-.")):
        ax.plot(s, ((1 / (1 - s / 100)) ** n_ - 1) * 100, color=col, ls=ls, label=f"$n$ = {n_}")
    ax.set_xlabel("Speed loss at constant power (%)"); ax.set_ylabel("Power increase at constant speed (%)")
    ax.set_title("Converting speed loss to power: the exponent matters")
    ax.legend(frameon=False)
    save(fig, "f1_6_speedloss_power")


# ---------------------------------------------------------------- Chapter 2
def f2_1_vectors():
    fig, ax = plt.subplots(figsize=(5.8, 2.6))
    ax.axis("off")
    arr = dict(arrowstyle="-|>", mutation_scale=13, lw=1.8)
    ax.add_patch(FancyArrowPatch((0, 2.0), (12.6, 2.0), color=C["blue"], **arr))
    ax.add_patch(FancyArrowPatch((12.6, 1.0), (10.4, 1.0), color=C["orange"], **arr))
    ax.add_patch(FancyArrowPatch((0, 0.0), (10.4, 0.0), color=C["green"], **arr))
    for x, y0, y1 in ((12.6, 1.0, 2.0), (10.4, 0.0, 1.0)):
        ax.plot([x, x], [y0, y1], ls=":", lw=0.8, color=C["grey"])
    ax.text(6.3, 2.25, "Speed through water, STW = 12.6 kn (the speed the hull experiences)", color=C["blue"], ha="center", fontsize=7.8)
    ax.text(10.0, 1.0, "Current 2.2 kn\nagainst the ship", color=C["orange"], ha="right", va="center", fontsize=7.8)
    ax.text(5.2, -0.45, "Speed over ground, SOG = 10.4 kn (progress over the ground)", color=C["green"], ha="center", fontsize=7.8)
    ax.set_xlim(-0.3, 13.6); ax.set_ylim(-0.8, 2.6)
    ax.set_title("$\\vec V_{SOG} = \\vec V_{STW} + \\vec V_{current}$", fontsize=10)
    save(fig, "f2_1_vectors")


def f2_2_petrel_log():
    """Speed-log residual for Petrel by month, against hindcast current, with the truth for comparison."""
    d = clean()
    g = d[(d.vessel == "Petrel") & d.report_type.eq("NOON")].copy()
    g["r"] = (g.speed_og_kn - g.speed_tw_kn) - g.hc_current_kn
    g["month"] = g.report_utc.dt.to_period("M").dt.to_timestamp()
    m = g.groupby("month").r.agg(["mean", "std", "size"])
    rho = g.r.autocorr()
    neff = m["size"] * (1 - rho) / (1 + rho)
    se = m["std"] / np.sqrt(neff.clip(lower=1))
    t = truth_daily(); t = t[t.vessel == "Petrel"]
    t["month"] = t.date.dt.to_period("M").dt.to_timestamp()
    tm = t.groupby("month").log_bias.mean()
    fig, ax = plt.subplots()
    ax.errorbar(m.index, -m["mean"], yerr=1.96 * se, fmt="o", ms=3, color=C["orange"], lw=0.8, capsize=2,
                label="Estimated log bias (monthly mean, 95% CI)")
    ax.plot(tm.index, tm.values, color="k", lw=1, label="True bias (known because the data are synthetic)")
    ax.axhline(0, color=C["grey"], lw=0.6)
    ax.set_ylabel("Speed log reads high by (knots)")
    ax.set_title("Petrel: estimating speed-log bias from SOG, STW and hindcast current")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, fontsize=7.5)
    ax.set_ylim(-0.6, 0.9)
    mark_events(ax, "Petrel")
    save(fig, "f2_2_petrel_log")
    put("c2_petrel_rho", round(rho, 2))
    pk = (-m["mean"]).idxmax()
    put("c2_petrel_peak_month", str(pk.date())[:7]); put("c2_petrel_peak_kn", round(float((-m["mean"]).max()), 2))
    pre = g[g.report_utc < "2024-10-01"]; post = g[g.report_utc > "2025-02-15"]
    put("c2_petrel_pre_bias", round(float(-pre.r.mean()), 2)); put("c2_petrel_post_bias", round(float(-post.r.mean()), 2))
    put("c2_petrel_typ_sd", round(float(g.r.std()), 2))


def f2_3_wind_angle():
    p = par.loc["Cormorant"]
    vs = 13 * KN; w = 20 * KN
    ang = np.arange(0, 181, 5)
    out = []
    for a in ang:
        psi = math.radians(a)
        rx, ry = w * math.cos(psi) + vs, w * math.sin(psi)
        vr2, psir = rx ** 2 + ry ** 2, math.atan2(ry, rx)
        r = 0.5 * 1.225 * p.transverse_area_laden_m2 * (0.8 * math.cos(psir) * vr2 - 0.8 * vs ** 2)
        out.append(r * vs / p.propulsive_eff / 1000)
    fig, ax = plt.subplots(figsize=(5.8, 3.2))
    ax.plot(ang, out, color=C["blue"])
    ax.axhline(0, color=C["grey"], lw=0.6)
    ax.set_xlabel("True wind direction relative to bow (degrees; 0 = head wind)")
    ax.set_ylabel("Added power (kW)")
    ax.set_title("Cormorant laden at 13 kn in a 20-knot true wind: wind correction by direction")
    save(fig, "f2_3_wind_angle")
    put("c2_wind_head_kw", round(out[0])); put("c2_wind_follow_kw", round(out[-1]))


def f2_4_stawave():
    hs = np.linspace(0, 3.5, 36)
    fig, ax = plt.subplots(figsize=(5.8, 3.2))
    for v in ("Cormorant", "Petrel", "Fulmar"):
        p = par.loc[v]
        vs = {"Cormorant": 13.0, "Petrel": 13.5, "Fulmar": 18.0}[v]
        r = (1 / 16) * 1025 * 9.81 * hs ** 2 * p.beam_m * np.sqrt(p.beam_m / p.l_bwl_m)
        ax.plot(hs, r * vs * KN / p.propulsive_eff / 1000, color=SHIP_C[v], ls=SHIP_LS[v], label=f"{v} at {vs:g} kn")
    ax.axvline(1.25, color=C["grey"], ls="--", lw=0.8); ax.text(1.29, 1950, "Douglas sea state 3\nupper limit", fontsize=7, color=C["grey"], va="top")
    ax.set_xlabel("Significant wave height, head seas (m)"); ax.set_ylabel("Added power, STAWAVE-1 (kW)")
    ax.set_title("Added power in head waves grows with the square of wave height")
    ax.legend(frameon=False)
    save(fig, "f2_4_stawave")


def f2_5_shallow():
    v = np.linspace(8, 22, 60)
    fig, ax = plt.subplots(figsize=(5.8, 3.2))
    for s in ("Cormorant", "Petrel", "Fulmar"):
        p = par.loc[s]
        hmin = np.maximum(3 * np.sqrt(p.beam_m * p.design_draft_m), 2.75 * (v * KN) ** 2 / 9.81)
        ax.plot(v, hmin, color=SHIP_C[s], ls=SHIP_LS[s], label=f"{s}, laden: ISO criterion")
        ax.axhline(3 * p.design_draft_m, color=SHIP_C[s], ls=":", lw=0.9)
    ax.text(8.2, 3 * 14.43 + 2.5, "Dotted lines: three times draught (rule of thumb)", fontsize=7, color=C["grey"])
    ax.set_xlabel("Speed (knots)"); ax.set_ylabel("Minimum water depth (m)")
    ax.set_title("Shallow-water exclusion depth: formula against rule of thumb")
    ax.legend(frameon=False, loc="lower right"); ax.set_ylim(0, 75)
    save(fig, "f2_5_shallow")


def f2_6_wave_sensitivity():
    """Cormorant trend before the 2024 clean: slope against the wave-height filter, with and without correction."""
    c = clean()
    out = []
    for corr in (True, False):
        d = h.speed_loss(c, correct_weather=corr)
        for hmax in (1.0, 1.5, 2.0, 2.5, 3.0, 4.0):
            f = h.iso_like_filter(d, max_wave=hmax, max_bf=9)
            g = f[(f.vessel == "Cormorant") & (f.report_utc < "2024-04-14")]
            t = (g.report_utc - g.report_utc.min()).dt.days / 365.25
            slope = np.polyfit(t, g.speed_loss_pct, 1)[0]
            out.append((corr, hmax, slope, len(g), g.speed_loss_pct.std()))
    o = pd.DataFrame(out, columns=["corrected", "hmax", "slope", "n", "sd"])
    fig, ax = plt.subplots(figsize=(5.8, 3.2))
    for corr, col, fmt, lab in ((True, C["blue"], "o-", "Wind and wave corrected"), (False, C["orange"], "s--", "Uncorrected")):
        g = o[o.corrected == corr]
        ax.plot(g.hmax, g.slope, fmt, color=col, label=lab)
    ax.set_xlabel("Maximum hindcast significant wave height kept (m)")
    ax.set_ylabel("Fitted trend in speed loss (points per year)")
    ax.set_title("Cormorant, Jan 2023 to Apr 2024: does the trend survive the filter choice?")
    ax.legend(frameon=False)
    save(fig, "f2_6_wave_sensitivity")
    put("c2_sens", o.round(3).to_dict(orient="records"))


if __name__ == "__main__":
    for f in [f1_1_resistance_split, f1_2_schultz, f1_3_power_chain, f1_4_reference_curves, f1_5_propeller_curve,
              f1_6_speedloss_power, f2_1_vectors, f2_2_petrel_log, f2_3_wind_angle, f2_4_stawave, f2_5_shallow,
              f2_6_wave_sensitivity]:
        f(); print("done", f.__name__)
