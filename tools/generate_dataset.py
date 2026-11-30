"""Generate the synthetic fleet dataset for the Vessel Performance Analytics course.

All vessels, IMO numbers and reports are fictional. Nothing here represents a real ship.
Run:  python tools/generate_dataset.py      (seeded, so output is reproducible)
      python tools/generate_dataset.py --seed 12345 --out ../private_fleet
      (a different seed gives a different fleet with its own truth files, for assessed work)

Public files go to data/. Answer-key files go to truth/. Instructors may prefer that these are not
given to learners before their own analysis is complete.
"""
import math
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
TRUTH = ROOT / "truth"
DATA.mkdir(parents=True, exist_ok=True)
TRUTH.mkdir(parents=True, exist_ok=True)

SEED = 19030
# The published files were written on Windows with CRLF line endings. Writing them explicitly
# makes a rebuild byte-identical on every platform.
EOL = "\r\n"
RHO_AIR, RHO_SW, G = 1.225, 1025.0, 9.81
KN = 0.514444
START, END = pd.Timestamp("2023-01-01"), pd.Timestamp("2026-06-30")

VESSELS = {
    "Cormorant": dict(
        imo="9900011", type="Bulk carrier", dwt=81800, gt=43200, teu=None, lbp=225.0, b=32.26, td=14.43,
        tb=7.60, cb=0.86, l_bwl=70.0, mcr=11500, rpm_mcr=98.0, pitch=5.95, n=3.20, laden_kw=9300, laden_kn=14.0,
        ballast_kn=14.6, ballast_kw=8100, a_t_laden=560, a_t_ballast=880, eta_d=0.70, s_min=168.0, s_in=1.015,
        ae_sea=2.2, ae_port=3.2, blr_port=1.6, f0=1.035, growth=0.00016, idle=0.00025, has_power=True,
        load_mean=0.52, cx=0.95, foc_bias=0.008, log_bias=0.08,
    ),
    "Petrel": dict(
        imo="9900022", type="Oil tanker", dwt=49900, gt=29800, teu=None, lbp=176.0, b=32.20, td=13.30,
        tb=7.20, cb=0.81, l_bwl=60.0, mcr=8700, rpm_mcr=107.0, pitch=5.25, n=3.25, laden_kw=7600, laden_kn=14.3,
        ballast_kn=15.0, ballast_kw=6800, a_t_laden=520, a_t_ballast=780, eta_d=0.70, s_min=171.0, s_in=1.020,
        ae_sea=2.6, ae_port=3.8, blr_port=6.0, f0=1.028, growth=0.00014, idle=0.00020, has_power=False,
        load_mean=0.58, cx=0.85, foc_bias=0.004, log_bias=0.05,
    ),
    "Fulmar": dict(
        imo="9900034", type="Container ship", dwt=52300, gt=41000, teu=4250, lbp=247.0, b=32.25, td=12.50,
        tb=9.60, cb=0.62, l_bwl=85.0, mcr=36000, rpm_mcr=104.0, pitch=7.70, n=3.40, laden_kw=22000, laden_kn=20.5,
        ballast_kn=21.2, ballast_kw=20500, a_t_laden=1050, a_t_ballast=1100, eta_d=0.68, s_min=163.0, s_in=1.012,
        ae_sea=8.0, ae_port=6.0, blr_port=1.2, f0=1.022, growth=0.00012, idle=0.00012, has_power=True,
        load_mean=0.33, cx=1.05, foc_bias=0.003, log_bias=0.10,
    ),
}

# name, country, EU/EEA port?, warm water?
PORTS = {
    "Rotterdam": (True, False), "Gdansk": (True, False), "Piraeus": (True, False), "Santos": (False, True),
    "Qingdao": (False, False), "Singapore": (False, True), "Richards Bay": (False, True), "Paradip": (False, True),
    "Fujairah": (False, True), "Newcastle AU": (False, False), "Houston": (False, True), "Antwerp": (True, False),
    "Ras Tanura": (False, True), "Sikka": (False, True), "Algeciras": (True, False), "Port Said": (False, True),
    "Colombo": (False, True), "Hamburg": (True, False), "Jebel Ali": (False, True), "Nhava Sheva": (False, True),
}
ROUTES = {
    "Cormorant": [("Santos", "Qingdao", 11200, "LADEN"), ("Qingdao", "Newcastle AU", 4100, "BALLAST"),
                  ("Newcastle AU", "Paradip", 5700, "LADEN"), ("Paradip", "Richards Bay", 4300, "BALLAST"),
                  ("Richards Bay", "Rotterdam", 6900, "LADEN"), ("Rotterdam", "Santos", 5300, "BALLAST"),
                  ("Santos", "Gdansk", 5700, "LADEN"), ("Gdansk", "Santos", 5900, "BALLAST")],
    "Petrel": [("Ras Tanura", "Sikka", 1100, "LADEN"), ("Sikka", "Rotterdam", 6400, "LADEN"),
               ("Rotterdam", "Houston", 5000, "BALLAST"), ("Houston", "Antwerp", 5000, "LADEN"),
               ("Antwerp", "Ras Tanura", 6600, "BALLAST"), ("Ras Tanura", "Singapore", 3700, "LADEN"),
               ("Singapore", "Ras Tanura", 3700, "BALLAST"), ("Fujairah", "Piraeus", 3500, "LADEN"),
               ("Piraeus", "Fujairah", 3500, "BALLAST")],
    "Fulmar": [("Singapore", "Colombo", 1570, "LADEN"), ("Colombo", "Jebel Ali", 1950, "LADEN"),
               ("Jebel Ali", "Port Said", 2850, "LADEN"), ("Port Said", "Algeciras", 1900, "LADEN"),
               ("Algeciras", "Hamburg", 1500, "LADEN"), ("Hamburg", "Antwerp", 360, "LADEN"),
               ("Antwerp", "Algeciras", 1250, "LADEN"), ("Algeciras", "Port Said", 1900, "LADEN"),
               ("Port Said", "Nhava Sheva", 2950, "LADEN"), ("Nhava Sheva", "Singapore", 2450, "BALLAST")],
}
# Maintenance: type, date, multiplier on (F-1) that remains, new F-floor, new growth rate.
EVENTS = {
    "Cormorant": [("UW_HULL_CLEAN", "2024-04-14", 0.40, None), ("PROPELLER_POLISH", "2024-04-15", 0.90, None),
                  ("DRYDOCK_RECOAT", "2025-06-10", 0.0, 0.00011)],
    "Petrel": [("PROPELLER_POLISH", "2025-03-12", 0.80, None), ("UW_HULL_CLEAN", "2025-09-20", 0.55, None)],
    "Fulmar": [("UW_HULL_CLEAN", "2024-07-02", 0.50, None)],
}
HIDDEN = {
    "Cormorant_idle": ("2024-12-02", "2025-01-18"),     # undisclosed idle period at warm anchorage
    "Petrel_log": ("2024-10-15", "2025-02-10"),         # speed log drift, recalibrated at end
    "Fulmar_sfoc": ("2025-08-05", "2025-11-20"),        # fuel-system fault, overhaul at end
}


def displacement(v, t):
    """Mean draft to displacement [t]. Block coefficient rises gently with draft."""
    return v["cb"] * (t / v["td"]) ** 0.10 * v["lbp"] * v["b"] * t * RHO_SW / 1000.0


def p_clean(v, speed, disp, trim_m=0.0):
    """Clean-hull calm-water delivered-to-shaft power [kW]."""
    d_l, d_b = displacement(v, v["td"]), displacement(v, v["tb"])
    c_l = d_l ** (2 / 3) * v["laden_kn"] ** v["n"] / v["laden_kw"]
    c_b = d_b ** (2 / 3) * v["ballast_kn"] ** v["n"] / v["ballast_kw"]
    x = np.clip((np.log(disp) - np.log(d_b)) / (np.log(d_l) - np.log(d_b)), -0.3, 1.3)
    c = np.exp(np.log(c_b) + x * (np.log(c_l) - np.log(c_b)))
    return disp ** (2 / 3) * speed ** v["n"] / c * (1 + 0.006 * abs(trim_m - (-2.4 * (1 - x))))


def r_wind_kn(v, speed, wind, psi_deg, cond):
    a = v["a_t_laden"] if cond == "LADEN" else v["a_t_ballast"]
    vs = speed * KN
    w = wind * KN
    psi = math.radians(psi_deg)
    rel_x = w * math.cos(psi) + vs
    rel_y = w * math.sin(psi)
    vr2 = rel_x ** 2 + rel_y ** 2
    psir = math.atan2(rel_y, rel_x)
    # Ship-specific coefficient with extra drag off the bow. The labs use a simpler 0.8 cos(psi).
    cx = v["cx"] * math.cos(psir) * (1 + 0.3 * math.sin(psir) ** 2)
    return 0.5 * RHO_AIR * a * (cx * vr2 - v["cx"] * vs ** 2) / 1000.0


def r_wave_kn(v, h, psi_deg, cond="LADEN", speed=None, sea_factor=1.0):
    """Added resistance in waves. Depends on loading, speed and wave period (sea_factor),
    none of which the STAWAVE-1 formula in the labs can see."""
    base = (1 / 16) * RHO_SW * G * h ** 2 * v["b"] * math.sqrt(v["b"] / v["l_bwl"]) / 1000.0
    d = 0.15 + 0.85 * ((1 + math.cos(math.radians(psi_deg))) / 2) ** 1.1
    loading = 1.25 if cond == "BALLAST" else 0.85
    pace = (max(speed, 4.0) / v["laden_kn"]) ** 0.6 if speed else 1.0
    return base * d * loading * pace * sea_factor


def shallow_factor(v, speed, depth, t):
    if depth >= 150:
        return 1.0
    am = v["b"] * t * 0.98
    vs = speed * KN
    dv = 0.1242 * (am / depth ** 2 - 0.05) + 1 - math.sqrt(math.tanh(G * depth / vs ** 2))
    dv = float(np.clip(dv, 0, 0.12))
    return (1 / (1 - dv)) ** v["n"]


def solve_speed(v, p_kw, disp, trim, F, wind, psi, h, depth, t, cond, sea_factor=1.0):
    lo, hi = 2.0, 30.0
    for _ in range(40):
        s = 0.5 * (lo + hi)
        need = p_clean(v, s, disp, trim) * F * shallow_factor(v, s, depth, t)
        extra = (r_wind_kn(v, s, wind, psi, cond) + r_wave_kn(v, h, psi, cond, s, sea_factor)) * s * KN / (v["eta_d"] * 0.94)
        if need + extra > p_kw:
            hi = s
        else:
            lo = s
    return 0.5 * (lo + hi)


ECA_PORTS = {"Rotterdam", "Gdansk", "Antwerp", "Hamburg", "Houston"}
ECA_NM = 650.0


def sfoc_iso(v, load):
    return v["s_min"] * (1 + 0.36 * (load - 0.72) ** 2)


def beaufort(kn):
    edges = [1, 4, 7, 11, 17, 22, 28, 34, 41, 48, 56, 64]
    return int(np.searchsorted(edges, kn))


def simulate(name, v, rng):
    rows, truth, bunkers = [], [], []
    F = v["f0"]
    growth = v["growth"]
    events = [(pd.Timestamp(d), k, keep, g) for k, d, keep, g in EVENTS[name]]
    idle_s, idle_e = (pd.Timestamp(x) for x in HIDDEN["Cormorant_idle"])
    log_s, log_e = (pd.Timestamp(x) for x in HIDDEN["Petrel_log"])
    sf_s, sf_e = (pd.Timestamp(x) for x in HIDDEN["Fulmar_sfoc"])
    date = START
    route_i = int(rng.integers(0, len(ROUTES[name])))
    rob = {"Cormorant": 2200.0, "Petrel": 1500.0, "Fulmar": 3600.0}[name]
    lcv = 40.9
    bunker_i = 0
    ws, wv = 18.0, 2.0  # weather AR state
    e_wind, e_wave, e_cur, sea_ln, resid = 0.0, 0.0, 0.0, 0.0, 0.0  # persistent, day-to-day correlated errors
    theft_done = False
    idle_done = False
    short_done = False
    voyage_no = 0

    def age(F, days_warm_idle=False, warm=True, hidden=False):
        rate = growth + (0.0012 if hidden else (v["idle"] if days_warm_idle else 0) * (1 if warm else 0.35))
        return F + rate * (1 + rng.normal(0, 0.1))

    while date <= END:
        frm, to, dist, cond = ROUTES[name][route_i % len(ROUTES[name])]
        route_i += 1
        voyage_no += 1
        vid = f"{name[:3].upper()}-{voyage_no:03d}"
        eu_f, warm_f = PORTS[frm]
        eu_t, _ = PORTS[to]
        scope = 100 if eu_f and eu_t else (50 if eu_f or eu_t else 0)
        t = v["td"] * rng.uniform(0.93, 1.00) if cond == "LADEN" else v["tb"] * rng.uniform(0.97, 1.05)
        if name == "Fulmar":
            t = (v["td"] - rng.uniform(0.6, 2.0)) if cond == "LADEN" else v["tb"] * rng.uniform(1.0, 1.12)
        trim = rng.normal(-0.2, 0.25) if cond == "LADEN" else rng.normal(-2.4, 0.4)
        disp = displacement(v, t)
        cargo = max(disp - (displacement(v, v["td"]) - v["dwt"]) - rng.uniform(1800, 3200), 0) if cond == "LADEN" else 0
        # voyage-level engine order: an owner's speed instruction expressed as engine load
        load = np.clip(rng.normal(v["load_mean"], 0.05), 0.36, 0.75)
        if name == "Fulmar":
            load = np.clip(rng.normal(v["load_mean"], 0.04), 0.25, 0.48)
        remain = float(dist)
        first = True
        torque_bias = rng.normal(0, 0.005)   # per-voyage sensor offset
        draft_err = rng.normal(0, 0.15)      # departure draft copied forward, not re-read at sea
        voy_log_bias = rng.normal(0, 0.06)   # log fouling and calibration wander
        while remain > 0 and date <= END:
            # weather AR(1) with a winter uplift
            winter = 1 + 0.25 * math.cos(2 * math.pi * (date.day_of_year - 15) / 365)
            ws = 0.65 * ws + 0.35 * rng.gamma(4.0, 3.9) * winter
            wv = 0.55 * wv + 0.45 * max(0.3, 0.0045 * ws ** 2 + rng.gamma(2.0, 0.30))
            psi = float(rng.uniform(0, 180))
            psi_w = float(np.clip(psi + rng.normal(0, 18), 0, 180))
            cur = float(np.clip(rng.normal(0, 0.42), -1.5, 1.5))
            e_wind = 0.7 * e_wind + rng.normal(0, 0.06)
            e_wave = 0.7 * e_wave + rng.normal(0, 0.14)
            e_cur = 0.6 * e_cur + rng.normal(0, 0.16)
            sea_ln = 0.6 * sea_ln + rng.normal(0, 0.32)   # wave period and spectrum effects, unseen by hindcast
            resid = 0.6 * resid + rng.normal(0, 0.012)    # steering, autopilot, hull micro-effects
            coastal = remain < 260 or first
            depth = float(rng.uniform(32, 110)) if coastal and rng.random() < 0.6 else float(rng.uniform(300, 5200))
            sea_t = float(np.clip(rng.normal(25 if warm_f else 14, 4), 1, 33))

            # Hull fouling physics, event resets.
            for ev in list(events):
                if date >= ev[0]:
                    F = 1.012 if ev[2] == 0.0 else 1 + (F - 1) * ev[2]
                    if ev[3] is not None:
                        growth = ev[3]
                    events.remove(ev)
            F += (growth * (1.35 if sea_t > 20 else 0.75)) * (1 + rng.normal(0, 0.1))  # warm water fouls faster

            hours = 24.0 + (rng.choice([-1, 1]) if rng.random() < 0.05 else 0)
            rtype = "NOON"
            if first:
                hours = float(rng.uniform(5, 16))
                rtype = "DEPARTURE"
            p_order = load * v["mcr"]
            if wv > 5.0:
                p_order *= 0.86  # master eases down in heavy weather
            p_true = p_order * (1 + rng.normal(0, 0.012))
            # Colder, more viscous water and unmodelled steering effects act like a change in hull state.
            F_day = F * (1 + 0.0012 * (15 - sea_t)) * (1 + resid)
            sp = solve_speed(v, p_true, disp, trim, F_day, ws, psi, wv * rng.uniform(0.92, 1.08), depth, t, cond, math.exp(sea_ln))
            dist_tw = sp * hours
            dist_og = (sp + cur) * hours
            if dist_og >= remain:
                hours2 = max(remain / max(sp + cur, 3), 2.0)
                hours, dist_tw, dist_og = hours2, sp * hours2, remain
                rtype = "ARRIVAL"
            remain -= dist_og

            load_true = p_true / v["mcr"]
            fault = 1.0
            if name == "Fulmar" and sf_s <= date < sf_e:
                fault = 1 + 0.015 + 0.055 * (date - sf_s).days / (sf_e - sf_s).days
            ageing = 1 + 0.004 * (date - START).days / 365
            sfoc_real = sfoc_iso(v, load_true) * v["s_in"] * ageing * fault * (1 + rng.normal(0, 0.006))
            eca_day = (frm in ECA_PORTS and dist - remain < ECA_NM) or (to in ECA_PORTS and remain < ECA_NM + dist_og)
            day_lcv = 42.7 if eca_day else lcv
            day_fuel = "MGO" if eca_day else "VLSFO"
            me_foc = p_true * hours * sfoc_real / 1e6 * 42.7 / day_lcv
            me_rep = me_foc * (1 + v["foc_bias"] + rng.normal(0, 0.006))
            ae_foc = v["ae_sea"] * hours / 24 * (1 + rng.normal(0, 0.06))
            blr = (0.9 if sea_t < 8 else 0.0) * hours / 24 * (1 + rng.normal(0, 0.1))
            rob -= me_foc + ae_foc + blr
            if name == "Cormorant" and not theft_done and date >= pd.Timestamp("2025-02-20"):
                rob -= 42.0
                theft_done = True
                truth.append(dict(row_kind="note", vessel=name, date=date, note="unexplained ROB loss 42 t"))

            logbias = v["log_bias"] + voy_log_bias
            if name == "Petrel" and log_s <= date < log_e:
                logbias += 0.45 * (date - log_s).days / (log_e - log_s).days
            stw_rep = sp + logbias + rng.normal(0, 0.10)
            slip = 0.14 + 0.45 * (F - 1) + 0.0035 * wv ** 2 + rng.normal(0, 0.004)
            rpm = sp * (1852 / 60) / (v["pitch"] * (1 - slip))
            power_meas = p_true * (1 + torque_bias + rng.normal(0, 0.010)) if v["has_power"] else np.nan

            w_rep = ws * rng.normal(0.96, 0.08)
            wave_rep = max(0.5, round((wv * rng.normal(0.92, 0.1)) * 2) / 2)
            rows.append(dict(
                vessel=name, imo=v["imo"], report_utc=date + pd.Timedelta(hours=12), report_type=rtype, voyage_id=vid,
                from_port=frm, to_port=to, eu_scope_pct=scope, condition=cond,
                draft_fwd_m=round(t + draft_err + trim / 2 + rng.normal(0, 0.03), 2), draft_aft_m=round(t + draft_err - trim / 2 + rng.normal(0, 0.03), 2),
                cargo_mt=round(cargo, 0), steaming_hours=round(hours, 2), distance_og_nm=round(dist_og, 1),
                distance_tw_nm=round((stw_rep * hours), 1), speed_og_kn=round(dist_og / hours, 2), speed_tw_kn=round(stw_rep, 2),
                rpm=round(rpm, 1), shaft_power_kw=round(power_meas, 0) if v["has_power"] else np.nan,
                me_foc_mt=round(me_rep, 2), ae_foc_mt=round(ae_foc, 2), blr_foc_mt=round(blr, 2), me_fuel=day_fuel,
                ae_fuel=day_fuel, lcv_mj_kg=round(day_lcv, 2), wind_bf_rep=beaufort(w_rep), wind_kn_rep=round(w_rep, 0),
                wind_rel_dir_deg=int(round(psi / 10) * 10), wave_m_rep=wave_rep, sea_temp_c=round(sea_t, 1), water_depth_m=round(depth, 0),
                hc_wind_kn=round(ws * (1 + e_wind) * rng.normal(1.0, 0.04), 1), hc_wave_m=round(wv * (1 + e_wave) * rng.normal(1.0, 0.05), 2),
                hc_wave_dir_deg=int(round(psi_w)), hc_current_kn=round(cur + e_cur + rng.normal(0, 0.06), 2), rob_mt=round(rob, 1),
                remarks="Speed reduced, heavy weather" if wv > 5.0 else ("Changed over to MGO" if eca_day and first else ""),
            ))
            truth.append(dict(row_kind="day", vessel=name, date=date, F=round(F, 5), sfoc_fault=round(fault, 4),
                              speed_loss_true_pct=round((F ** (-1 / v["n"]) - 1) * 100, 3), v_true=round(sp, 3), p_true=round(p_true, 1),
                              disp=round(disp, 0), sfoc_true=round(sfoc_real, 2), log_bias=round(logbias, 3), rep_type=rtype))
            first = False
            date += pd.Timedelta(days=1)

        # Port stay
        days = int(rng.integers(2, 6)) if name != "Fulmar" else int(rng.integers(1, 3))
        idle_extra = 0
        if name == "Cormorant" and not idle_done and date >= idle_s:
            idle_extra = 47  # undisclosed lay-up, starts at the first port call on or after idle_s
            idle_done = True
            HIDDEN["Cormorant_idle"] = (str((date + pd.Timedelta(days=days)).date()), str((date + pd.Timedelta(days=days + 47)).date()))
        at_eu = PORTS[to][0]
        port_warm = PORTS[to][1]
        if rob < {"Cormorant": 1350, "Petrel": 800, "Fulmar": 1900}[name] and date <= END:
            qty = {"Cormorant": 1500.0, "Petrel": 1200.0, "Fulmar": 3500.0}[name]
            lcv = float(rng.uniform(40.3, 41.6))
            bunker_i += 1
            receive = qty * (1 + rng.normal(-0.002, 0.002))
            note = ""
            if name == "Cormorant" and not short_done and date >= pd.Timestamp("2024-09-15"):
                receive = qty * 0.981
                short_done = True
                note = "shortfall injected"
            rob += receive
            bunkers.append(dict(vessel=name, stem_date=date.date(), port=to, grade="VLSFO", bdn_qty_mt=qty, density_15c=round(float(rng.uniform(0.905, 0.955)), 4),
                                lcv_mj_kg=round(lcv, 2), sulphur_pct=round(float(rng.uniform(0.38, 0.49)), 2), _note=note, _received=round(receive, 1)))
        for d in range(days + idle_extra):
            if date > END:
                break
            for ev in list(events):
                if date >= ev[0]:
                    F = 1.012 if ev[2] == 0.0 else 1 + (F - 1) * ev[2]
                    if ev[3] is not None:
                        growth = ev[3]
                    events.remove(ev)
            F = age(F, days_warm_idle=True, warm=port_warm, hidden=d >= days)
            sea_t = float(np.clip(rng.normal(25 if port_warm else 14, 4), 1, 33))
            ae = v["ae_port"] * (1 + rng.normal(0, 0.08))
            bl = v["blr_port"] * (1 + rng.normal(0, 0.15))
            fuel = "MGO" if at_eu else "VLSFO"
            rob -= ae + bl
            rows.append(dict(
                vessel=name, imo=v["imo"], report_utc=date + pd.Timedelta(hours=12), report_type="PORT", voyage_id=vid, from_port=to, to_port=to,
                eu_scope_pct=100 if at_eu else 0, condition=cond, draft_fwd_m=round(t + trim / 2, 2), draft_aft_m=round(t - trim / 2, 2), cargo_mt=round(cargo, 0),
                steaming_hours=0.0, distance_og_nm=0.0, distance_tw_nm=0.0, speed_og_kn=0.0, speed_tw_kn=0.0, rpm=0.0, shaft_power_kw=0.0 if v["has_power"] else np.nan,
                me_foc_mt=0.0, ae_foc_mt=round(ae, 2), blr_foc_mt=round(bl, 2), me_fuel=fuel, ae_fuel=fuel, lcv_mj_kg=42.7 if fuel == "MGO" else round(lcv, 2),
                wind_bf_rep=3, wind_kn_rep=9, wind_rel_dir_deg=0, wave_m_rep=0.5, sea_temp_c=round(sea_t, 1), water_depth_m=20, hc_wind_kn=9.0, hc_wave_m=0.5, hc_wave_dir_deg=0,
                hc_current_kn=0.0, rob_mt=round(rob, 1),
                remarks="At anchorage, awaiting orders" if d >= days else "",
            ))
            truth.append(dict(row_kind="day", vessel=name, date=date, F=round(F, 5), sfoc_fault=1.0, speed_loss_true_pct=round((F ** (-1 / v["n"]) - 1) * 100, 3), rep_type="PORT"))
            date += pd.Timedelta(days=1)
    return rows, truth, bunkers


def inject_errors(df, rng):
    """Corrupt a known subset of rows. Each corruption is recorded for the answer key."""
    log = []
    sea = df.index[df.report_type == "NOON"].to_numpy()

    def take(frac, mask=None):
        pool = sea if mask is None else df.index[mask & (df.report_type == "NOON")].to_numpy()
        n = max(4, int(len(pool) * frac))
        return rng.choice(pool, n, replace=False)

    for i in take(0.004):
        log.append((df.at[i, "row_id"], "distance_decimal_slip", "distance_og_nm", df.at[i, "distance_og_nm"]))
        df.at[i, "distance_og_nm"] = round(df.at[i, "distance_og_nm"] * 10, 1)
    for i in take(0.004):
        log.append((df.at[i, "row_id"], "foc_decimal_slip", "me_foc_mt", df.at[i, "me_foc_mt"]))
        df.at[i, "me_foc_mt"] = round(df.at[i, "me_foc_mt"] / 10, 2)
    for i in take(0.003):
        log.append((df.at[i, "row_id"], "wave_decimal_slip", "wave_m_rep", df.at[i, "wave_m_rep"]))
        df.at[i, "wave_m_rep"] = df.at[i, "wave_m_rep"] * 10
    for i in take(0.003):
        log.append((df.at[i, "row_id"], "sog_stw_swap", "speed_og_kn", df.at[i, "speed_og_kn"]))
        a, b = df.at[i, "speed_og_kn"], df.at[i, "speed_tw_kn"]
        df.at[i, "speed_og_kn"], df.at[i, "speed_tw_kn"] = b + 1.8, a
    for i in take(0.004):
        log.append((df.at[i, "row_id"], "condition_mistagged", "condition", df.at[i, "condition"]))
        df.at[i, "condition"] = "BALLAST" if df.at[i, "condition"] == "LADEN" else "LADEN"
    for i in take(0.003):
        log.append((df.at[i, "row_id"], "hours_mismatch", "steaming_hours", df.at[i, "steaming_hours"]))
        df.at[i, "steaming_hours"] = 21.0
    for col, f in [("rpm", 0.008), ("speed_tw_kn", 0.008), ("me_foc_mt", 0.006), ("wave_m_rep", 0.01)]:
        for i in take(f):
            log.append((df.at[i, "row_id"], "missing_value", col, df.at[i, col]))
            df.at[i, col] = np.nan
    for i in take(0.004, df.shaft_power_kw.notna()):
        log.append((df.at[i, "row_id"], "power_zero", "shaft_power_kw", df.at[i, "shaft_power_kw"]))
        df.at[i, "shaft_power_kw"] = 0.0

    # Stuck RPM sensor episode on Fulmar: 9 consecutive noon reports with an identical value.
    ful = df.index[(df.vessel == "Fulmar") & (df.report_type == "NOON") & (df.report_utc > "2024-02-20")].to_numpy()[:9]
    stuck = df.at[ful[0], "rpm"]
    for i in ful[1:]:
        log.append((df.at[i, "row_id"], "stuck_sensor", "rpm", df.at[i, "rpm"]))
        df.at[i, "rpm"] = stuck

    # Wind reported in m/s rather than knots for 30 days on Petrel.
    pet = df.index[(df.vessel == "Petrel") & (df.report_type == "NOON") & (df.report_utc > "2023-09-10") & (df.report_utc < "2023-10-10")]
    for i in pet:
        log.append((df.at[i, "row_id"], "wind_unit_ms", "wind_kn_rep", df.at[i, "wind_kn_rep"]))
        df.at[i, "wind_kn_rep"] = round(df.at[i, "wind_kn_rep"] * 0.5144, 0)

    # Duplicated reports (resent with a new row id).
    dup = take(0.005)
    d = df.loc[dup].copy()
    d["row_id"] = [f"{o}D" for o in d.row_id]
    for rid, orig in zip(d.row_id, df.loc[dup, "row_id"]):
        log.append((rid, "duplicate_report", "*", orig))
    df = pd.concat([df, d], ignore_index=True).sort_values(["vessel", "report_utc", "row_id"]).reset_index(drop=True)
    return df, pd.DataFrame(log, columns=["row_id", "error_type", "column", "original_value"])


def ams_file(noon, truth, rng):
    """15-minute automated logging for Cormorant, Sep to Nov 2025, built around the same days as the noon reports."""
    v = VESSELS["Cormorant"]
    t = truth[(truth.vessel == "Cormorant") & (truth.row_kind == "day")]
    t = t[(t.date >= "2025-09-01") & (t.date < "2025-12-01") & (t.rep_type == "NOON")]
    out = []
    for _, r in t.iterrows():
        idx = pd.date_range(r.date, periods=96, freq="15min")
        p = r.p_true * (1 + 0.012 * np.cumsum(rng.normal(0, 0.12, 96)) / 3 + rng.normal(0, 0.012, 96))
        s = r.v_true * (1 + rng.normal(0, 0.006, 96))
        rud = rng.normal(0, 1.1, 96)
        # one short manoeuvre per ~4 days: alteration of course, load change
        if rng.random() < 0.25:
            k = rng.integers(10, 80)
            p[k : k + 6] *= rng.uniform(0.72, 0.9)
            s[k : k + 8] *= rng.uniform(0.9, 0.97)
            rud[k : k + 6] += rng.choice([-1, 1]) * rng.uniform(6, 16)
        pw = pd.DataFrame(dict(vessel="Cormorant", timestamp_utc=idx, stw_kn=np.round(s + 0.08, 2), sog_kn=np.round(s + rng.normal(0.05, 0.1), 2),
                               rpm=np.round(s * (1852 / 60) / (v["pitch"] * 0.84), 1), shaft_power_kw=np.round(p, 0), me_foc_kg_h=np.round(p * r.sfoc_true / 1000 * 42.7 / 41.0, 0),
                               rudder_deg=np.round(rud, 1)))
        out.append(pw)
    a = pd.concat(out, ignore_index=True)
    # sensor dropouts and a spike block
    a.loc[rng.choice(a.index, 40, replace=False), "shaft_power_kw"] = np.nan
    a.loc[rng.choice(a.index, 20, replace=False), "stw_kn"] = 0.0
    k = int(len(a) * 0.45)
    a.loc[k:k + 11, "me_foc_kg_h"] = 99999
    return a


def raw_exports(df):
    """Three operator-style files holding the ship-reported fields. Lab 1 harmonises them."""
    out = DATA / "raw_exports"
    out.mkdir(exist_ok=True)
    txt = lambda v, d=None: "" if pd.isna(v) else (f"{v:.{d}f}" if d is not None else str(v))
    c = df[df.vessel == "Cormorant"]
    a = pd.DataFrame({
        "Vessel": c.vessel.str.upper(), "Report Date (UTC)": c.report_utc.dt.strftime("%d-%b-%Y %H:%M"), "Rpt": c.report_type.map({"NOON": "N", "DEPARTURE": "D", "ARRIVAL": "A", "PORT": "P"}),
        "Voy": c.voyage_id, "Cond": c.condition.str[0], "Fwd": c.draft_fwd_m, "Aft": c.draft_aft_m, "Hrs": c.steaming_hours, "Dist OG": c.distance_og_nm, "Spd OG": c.speed_og_kn, "Spd TW": c.speed_tw_kn,
        "RPM": c.rpm, "SHP kW": c.shaft_power_kw, "ME VLSFO": c.me_foc_mt.where(c.me_fuel == "VLSFO", 0), "ME MGO": c.me_foc_mt.where(c.me_fuel == "MGO", 0),
        "AE t": c.ae_foc_mt, "Blr t": c.blr_foc_mt, "LCV": c.lcv_mj_kg, "BF": c.wind_bf_rep, "Wave m": c.wave_m_rep, "ROB": c.rob_mt, "Remarks": c.remarks})
    a.to_csv(out / "cormorant_vessel_portal.csv", index=False, lineterminator=EOL)
    p = df[df.vessel == "Petrel"].copy()
    off = p.voyage_id.map(lambda x: (int(x[-3:]) % 7) - 3)  # ship's clock offset from UTC, per voyage
    local = p.report_utc + pd.to_timedelta(off, unit="h")
    comma = lambda s, d: s.map(lambda v: "N/A" if pd.isna(v) else f"{v:.{d}f}".replace(".", ","))
    b = pd.DataFrame({
        "NOM_NAVIRE": p.vessel, "DATE_LOCALE": local.dt.strftime("%d/%m/%Y %H:%M"), "UTC_OFFSET_H": off, "TYPE": p.report_type, "VOYAGE": p.voyage_id, "ETAT": p.condition.map({"LADEN": "CHARGE", "BALLAST": "LEGE"}),
        "TE_AV": comma(p.draft_fwd_m, 2), "TE_AR": comma(p.draft_aft_m, 2), "HEURES": comma(p.steaming_hours, 2), "DIST_FOND_NM": comma(p.distance_og_nm, 1), "VIT_FOND": comma(p.speed_og_kn, 2), "VIT_EAU": comma(p.speed_tw_kn, 2),
        "RPM": comma(p.rpm, 1), "CONSO_PP_KG": (p.me_foc_mt * 1000).map(lambda v: "N/A" if pd.isna(v) else f"{v:.0f}"), "CARBURANT": p.me_fuel, "CONSO_AUX_KG": (p.ae_foc_mt * 1000).map(lambda v: f"{v:.0f}"), "CONSO_CHAUD_KG": (p.blr_foc_mt * 1000).map(lambda v: f"{v:.0f}"),
        "PCI": comma(p.lcv_mj_kg, 2), "VENT": p.wind_bf_rep.map(lambda v: f"BF {v}"), "HOULE_M": comma(p.wave_m_rep, 1), "ROB_T": comma(p.rob_mt, 1)})
    b.to_csv(out / "petrel_fleet_office.csv", index=False, sep=";", lineterminator=EOL)
    f = df[df.vessel == "Fulmar"]
    dash = lambda s, d, u="": s.map(lambda v: "-" if pd.isna(v) else f"{v:.{d}f}{u}")
    e = pd.DataFrame({
        "Date": f.report_utc.dt.strftime("%Y%m%d"), "Report": f.report_type.map({"NOON": "NOON REPORT", "DEPARTURE": "DEPARTURE NOTICE", "ARRIVAL": "ARRIVAL NOTICE", "PORT": "IN PORT"}), "Voyage": f.voyage_id, "From": f.from_port, "To": f.to_port, "Status": f.condition.str.title(),
        "Draft F/A": f.draft_fwd_m.map("{:.2f}".format) + "/" + f.draft_aft_m.map("{:.2f}".format), "Steaming": dash(f.steaming_hours, 2, " h"), "Distance": dash(f.distance_og_nm, 1, " nm"), "SOG": dash(f.speed_og_kn, 2, " kn"), "STW": dash(f.speed_tw_kn, 2, " kn"),
        "Revs": dash(f.rpm, 1), "Shaft power": dash(f.shaft_power_kw, 0, " kW"), "ME fuel": f.me_fuel + " " + dash(f.me_foc_mt, 2), "AE fuel": dash(f.ae_foc_mt, 2), "Boiler": dash(f.blr_foc_mt, 2), "LCV MJ/kg": dash(f.lcv_mj_kg, 2), "Wind": f.wind_bf_rep, "Sea m": dash(f.wave_m_rep, 1), "ROB": dash(f.rob_mt, 1), "Comments": f.remarks})
    with open(out / "fulmar_agent_report.csv", "w", encoding="utf-8", newline="") as h:
        h.write("FULMAR DAILY POSITION REPORT,,,\nExported by fleet office. All times UTC. Synthetic course data.,,,\n")
        e.to_csv(h, index=False, lineterminator=EOL)


def main():
    rng = np.random.default_rng(SEED)
    all_rows, all_truth, all_bunk = [], [], []
    for name, v in VESSELS.items():
        r, t, b = simulate(name, v, rng)
        all_rows += r
        all_truth += t
        all_bunk += b
    df = pd.DataFrame(all_rows).sort_values(["vessel", "report_utc"]).reset_index(drop=True)
    df.insert(0, "row_id", [f"R{i:05d}" for i in range(len(df))])
    clean = df.copy()
    df, err = inject_errors(df, rng)
    truth = pd.DataFrame(all_truth)

    df.drop(columns=["imo"]).to_csv(DATA / "noon_reports.csv", index=False, date_format="%Y-%m-%d %H:%M", lineterminator=EOL)
    clean.drop(columns=["imo"]).to_csv(TRUTH / "noon_reports_clean.csv", index=False, date_format="%Y-%m-%d %H:%M", lineterminator=EOL)
    err.to_csv(TRUTH / "injected_errors.csv", index=False, lineterminator=EOL)
    truth[truth.row_kind == "day"].drop(columns=["row_kind", "note"], errors="ignore").to_csv(TRUTH / "truth_daily.csv", index=False, lineterminator=EOL)

    bk = pd.DataFrame(all_bunk)
    bk.drop(columns=["_note", "_received"]).to_csv(DATA / "bunker_log.csv", index=False, lineterminator=EOL)
    bk.to_csv(TRUTH / "bunker_log_truth.csv", index=False, lineterminator=EOL)

    parts = []
    for name, v in VESSELS.items():
        parts.append(dict(vessel=name, imo_fictional=v["imo"], ship_type=v["type"], dwt=v["dwt"], gt=v["gt"], teu=v["teu"], lbp_m=v["lbp"], beam_m=v["b"],
                          design_draft_m=v["td"], ballast_draft_m=v["tb"], l_bwl_m=v["l_bwl"], mcr_kw=v["mcr"], rpm_at_mcr=v["rpm_mcr"], propeller_pitch_m=v["pitch"],
                          transverse_area_laden_m2=v["a_t_laden"], transverse_area_ballast_m2=v["a_t_ballast"], propulsive_eff=v["eta_d"], shaft_power_meter="yes" if v["has_power"] else "no"))
    pd.DataFrame(parts).to_csv(DATA / "vessel_particulars.csv", index=False, lineterminator=EOL)

    hy = []
    for name, v in VESSELS.items():
        for tt in np.arange(v["tb"] - 2.0, v["td"] + 2.01, 0.5):
            hy.append(dict(vessel=name, mean_draft_m=round(float(tt), 2), displacement_t=round(float(displacement(v, tt)), 0)))
    pd.DataFrame(hy).to_csv(DATA / "hydrostatics.csv", index=False, lineterminator=EOL)

    ref = []
    for name, v in VESSELS.items():
        for cond, tt, tr, src, bias, vc in [("LADEN", v["td"], 0.0, "model_test", 0.97, v["laden_kn"]), ("BALLAST", v["tb"], -2.4, "sea_trial_iso15016", 1.00, v["ballast_kn"])]:
            disp = displacement(v, tt)
            for s in np.arange(vc - 4.0, vc + 2.01, 1.0):
                ref.append(dict(vessel=name, condition=cond, source=src, mean_draft_m=round(tt, 2), displacement_t=round(float(disp), 0), trim_m=tr,
                                speed_kn=round(float(s), 1), power_kw=round(float(p_clean(v, s, disp, tr) * bias * (1 + rng.normal(0, 0.004))), 0)))
    pd.DataFrame(ref).to_csv(DATA / "reference_curves.csv", index=False, lineterminator=EOL)

    shop = []
    for name, v in VESSELS.items():
        for l in (25, 50, 75, 85, 100):
            shop.append(dict(vessel=name, load_pct=l, power_kw=round(v["mcr"] * l / 100), rpm=round(v["rpm_mcr"] * (l / 100) ** (1 / 3), 1), sfoc_iso_g_kwh=round(float(sfoc_iso(v, l / 100)), 1)))
    pd.DataFrame(shop).to_csv(DATA / "engine_shop_test.csv", index=False, lineterminator=EOL)

    mlog = []
    for name, ev in EVENTS.items():
        for k, d, *_ in ev:
            mlog.append(dict(vessel=name, event_date=d, event_type=k))
    mlog.append(dict(vessel="Petrel", event_date=HIDDEN["Petrel_log"][1], event_type="SPEED_LOG_RECALIBRATED"))
    mlog.append(dict(vessel="Fulmar", event_date=HIDDEN["Fulmar_sfoc"][1], event_type="ME_FUEL_SYSTEM_OVERHAUL"))
    pd.DataFrame(mlog).sort_values(["vessel", "event_date"]).to_csv(DATA / "maintenance_log.csv", index=False, lineterminator=EOL)

    raw_exports(df)
    ams_file(df, truth, rng).to_csv(DATA / "ams_15min_cormorant.csv", index=False, date_format="%Y-%m-%d %H:%M", lineterminator=EOL)

    pd.DataFrame([dict(key=k, start=s, end=e) for k, (s, e) in HIDDEN.items()]).to_csv(TRUTH / "hidden_events.csv", index=False, lineterminator=EOL)
    print(df.groupby(["vessel", "report_type"]).size().unstack())
    print("errors", err.error_type.value_counts().to_dict())


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Generate the synthetic fleet dataset.")
    ap.add_argument("--seed", type=int, default=SEED, help=f"random seed (default {SEED}, the published dataset)")
    ap.add_argument("--out", type=Path, default=ROOT, help="folder to receive data/ and truth/ (default: this repository)")
    args = ap.parse_args()
    SEED = args.seed
    DATA, TRUTH = args.out / "data", args.out / "truth"
    DATA.mkdir(parents=True, exist_ok=True)
    TRUTH.mkdir(parents=True, exist_ok=True)
    main()
