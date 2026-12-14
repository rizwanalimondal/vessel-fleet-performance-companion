"""Hour-by-hour simulation of one ship of the fleet extension.

The physics (resistance, wind and waves, shallow water, engine) is that of version 1,
imported from generate_dataset.py, so that the new ships behave like the old ones.
What is new is the geography: each ship follows real tracks between ports, keeps
ship's time by the zone it is in, and reports at local noon, so that reporting days
of 23 and 25 hours occur as they do at sea.
"""
import math

import numpy as np
import pandas as pd

import generate_dataset as g
from fleet_design import EVENTS, HIDDEN, PORTS, TRADES, WAYPOINTS

START, END = g.START, g.END + pd.Timedelta(hours=23)
NM_PER_RAD = 3440.065


# ---------------------------------------------------------------- geography
def _xyz(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    return (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))


def gc_distance(p, q):
    a, b = _xyz(*p), _xyz(*q)
    dot = max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b))))
    return math.acos(dot) * NM_PER_RAD


def gc_point(p, q, f):
    """Point a fraction f of the way from p to q along the great circle."""
    a, b = _xyz(*p), _xyz(*q)
    w = math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b)))))
    if w < 1e-9:
        return p
    s1, s2 = math.sin((1 - f) * w) / math.sin(w), math.sin(f * w) / math.sin(w)
    x, y, z = (s1 * u + s2 * v for u, v in zip(a, b))
    return (math.degrees(math.atan2(z, math.hypot(x, y))), math.degrees(math.atan2(y, x)))


def bearing(p, q):
    la1, la2 = math.radians(p[0]), math.radians(q[0])
    dl = math.radians(q[1] - p[1])
    y = math.sin(dl) * math.cos(la2)
    x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


class Track:
    """The polyline of one passage, from berth to berth through named turning points."""

    def __init__(self, frm, to, via):
        self.pts = [PORTS[frm][:2]] + [WAYPOINTS[w] for w in via] + [PORTS[to][:2]]
        self.seg = [gc_distance(a, b) for a, b in zip(self.pts, self.pts[1:])]
        self.length = sum(self.seg) * 1.03   # allowance for pilotage and coastal routeing

    def at(self, s):
        """Position and course after s nautical miles."""
        s = min(max(s / 1.03, 0.0), sum(self.seg))
        for (a, b), d in zip(zip(self.pts, self.pts[1:]), self.seg):
            if s <= d or d == self.seg[-1]:
                f = 0.0 if d == 0 else min(s / d, 1.0)
                pos = gc_point(a, b, f)
                return pos, bearing(pos, b) if f < 0.999 else bearing(a, b)
            s -= d
        return self.pts[-1], 0.0


def zone_of(lon):
    return int(max(-12, min(12, round(lon / 15.0))))


def in_eca(lat, lon):
    north_europe = lat > 48.5 and -5.5 < lon < 31.0
    north_america = (18.0 < lat < 31.5 and -98.0 < lon < -80.0) or (24.0 < lat < 46.0 and -82.0 < lon < -65.0 and lon < -0.9 * lat - 40)
    return north_europe or north_america


def sea_temperature(lat, when, rng):
    season = math.cos(2 * math.pi * (when.day_of_year - (15 if lat >= 0 else 197)) / 365)
    base = 29.0 - 0.42 * abs(lat) - 4.0 * season * min(abs(lat), 50) / 50
    return float(np.clip(base + rng.normal(0, 1.2), 0.5, 32.0))


# ---------------------------------------------------------------- weather
class Weather:
    """True weather at the ship, held at 00, 06, 12 and 18 UTC and constant between."""

    def __init__(self, rng):
        self.rng = rng
        self.ws, self.wdir, self.hs, self.cu, self.cv = 16.0, 220.0, 1.8, 0.0, 0.0
        self.e_wind, self.e_wave, self.e_cur = 0.0, 0.0, 0.0
        self.sea_ln = 0.0

    def step(self, lat, when):
        r = self.rng
        winter = 1 + 0.25 * math.cos(2 * math.pi * (when.day_of_year - (15 if lat >= 0 else 197)) / 365)
        storminess = 0.75 + 0.012 * min(abs(lat), 60)
        self.ws = 0.80 * self.ws + 0.20 * r.gamma(4.0, 3.9) * winter * storminess
        self.wdir = (self.wdir + r.normal(0, 25)) % 360
        swell = r.gamma(2.0, 0.30)
        self.hs = 0.75 * self.hs + 0.25 * max(0.3, 0.0045 * self.ws ** 2 + swell)
        self.cu = 0.85 * self.cu + r.normal(0, 0.16)
        self.cv = 0.85 * self.cv + r.normal(0, 0.16)
        self.e_wind = 0.8 * self.e_wind + r.normal(0, 0.05)
        self.e_wave = 0.8 * self.e_wave + r.normal(0, 0.10)
        self.e_cur = 0.7 * self.e_cur + r.normal(0, 0.10)
        self.sea_ln = 0.6 * self.sea_ln + r.normal(0, 0.30)
        self.wave_dir = (self.wdir + r.normal(0, 20)) % 360
        self.tp = 4.0 + 2.2 * math.sqrt(self.hs) + r.normal(0, 0.6)
        return self

    def hindcast(self, when, lat, lon):
        """What a provider would deliver for this time and place: wind in m/s components, current in m/s."""
        r = self.rng
        ws = self.ws * (1 + self.e_wind) * r.normal(1.0, 0.04) * g.KN
        to_dir = math.radians((self.wdir + 180) % 360)     # wind blows towards
        cu = (self.cu * g.KN) + self.e_cur * g.KN * 0.5 + r.normal(0, 0.03)
        cv = (self.cv * g.KN) + self.e_cur * g.KN * 0.5 + r.normal(0, 0.03)
        return dict(time_utc=when.strftime("%Y-%m-%dT%H:%M:%SZ"), lat=round(lat, 3), lon=round(lon, 3),
                    wind_u_ms=round(ws * math.sin(to_dir), 2), wind_v_ms=round(ws * math.cos(to_dir), 2),
                    hs_m=round(max(0.1, self.hs * (1 + self.e_wave) * r.normal(1.0, 0.05)), 2),
                    wave_dir_from_deg=int(round(self.wave_dir)) % 360, tp_s=round(max(3.0, self.tp), 1),
                    current_u_ms=round(cu, 2), current_v_ms=round(cv, 2))


def relative_angle(from_dir, heading):
    """Angle between where the weather comes from and the bow, 0 = head on, 180 = astern."""
    a = abs((from_dir - heading + 540) % 360 - 180)
    return a


# ---------------------------------------------------------------- the ship
class Sim:
    def __init__(self, name, v, seed_index, seed):
        self.name, self.v = name, v
        self.rng = np.random.default_rng([seed, seed_index])
        self.wx = Weather(self.rng)
        self.events = [(pd.Timestamp(d), k, keep, gr) for k, d, keep, gr in EVENTS.get(name, [])]
        self.hidden = {k.split("_", 1)[1]: (pd.Timestamp(a), pd.Timestamp(b)) for k, (a, b) in HIDDEN.items()
                       if k.startswith(name + "_")}
        self.F, self.growth = v["f0"], v["growth"]
        self.prop = 1.0
        self.hours = []          # one record per hour
        self.reports = []        # report events: (time, type, extra)
        self.truth_events = []   # what happened and when
        self.hindcast = []
        self.bunkers = []
        self.rob = {"Bulk carrier": 1900.0, "Oil tanker": 1500.0, "Container ship": 2600.0}[v["type"]]
        if v["dwt"] > 100000:
            self.rob = 2600.0
        self.lcv = 40.9
        self.t = START
        self.zone = 0
        self.voyage_no = 0
        self.voyages = {}

    # -------------------------------------------------- helpers
    def hidden_active(self, key, when):
        if key not in self.hidden:
            return False
        a, b = self.hidden[key]
        return a <= when < b

    def age(self, hours, sea_t, idle=False, hidden_idle=False):
        warm = sea_t > 20
        if hidden_idle:
            rate = self.growth + 0.0012
        elif idle:
            rate = self.growth + self.v["idle"] * (1 if warm else 0.35)
        else:
            rate = self.growth * (1.35 if warm else 0.75)
        self.F += rate * hours / 24 * (1 + self.rng.normal(0, 0.1))

    def apply_events(self, port):
        """Carry out any maintenance that has fallen due, at this port call. Returns extra days in dock."""
        extra = 0
        for ev in list(self.events):
            when, kind, keep, gr = ev
            if self.t >= when:
                if kind == "DRYDOCK_RECOAT":
                    self.F = 1.012
                    self.prop = 1.0
                    extra = 14
                elif kind == "PROPELLER_POLISH":
                    self.F = 1 + (self.F - 1) * keep
                elif kind != "UW_INSPECTION":
                    self.F = 1 + (self.F - 1) * keep
                if gr is not None:
                    self.growth = gr
                self.truth_events.append(dict(vessel=self.name, time_utc=self.t, event=kind, port=port,
                                              disclosed=True, F_after=round(self.F, 5)))
                self.events.remove(ev)
        if "uw_clean" in self.hidden:
            a, _ = self.hidden["uw_clean"]
            if self.t >= a:
                self.F = 1 + (self.F - 1) * 0.45
                self.truth_events.append(dict(vessel=self.name, time_utc=self.t, event="UW_HULL_CLEAN", port=port,
                                              disclosed=False, F_after=round(self.F, 5)))
                del self.hidden["uw_clean"]
        return extra

    # -------------------------------------------------- port stay
    def port_stay(self, port, days, cond, t_m, trim, cargo, vid, hidden_idle_days=0, remark=""):
        lat, lon = PORTS[port][:2]
        self.zone = zone_of(lon)
        eu, warm, eca = PORTS[port][2], PORTS[port][3], PORTS[port][4]
        extra = self.apply_events(port)
        stay_h = int(round((days + extra + hidden_idle_days) * 24 + self.rng.uniform(-6, 6)))
        if eu or eca:
            fuel, lcv = "MGO", 42.7
        else:
            fuel, lcv = "VLSFO", self.lcv
        self.bunker_if_needed(port)
        if eu or eca:
            lcv = 42.7
        else:
            lcv = self.lcv
        sea_t = sea_temperature(lat, self.t, self.rng)
        for h in range(stay_h):
            if self.t > END:
                return False
            if self.t.hour == 0:
                sea_t = sea_temperature(lat, self.t, self.rng)
            in_hidden = hidden_idle_days > 0 and h >= (days + extra) * 24
            self.age(1, sea_t if warm else min(sea_t, 18), idle=True, hidden_idle=in_hidden)
            ae = self.v["ae_port"] / 24 * (1 + self.rng.normal(0, 0.05))
            bl = self.v["blr_port"] / 24 * (1 + self.rng.normal(0, 0.10))
            self.rob -= ae + bl
            self.hours.append(dict(t=self.t, at_sea=False, lat=lat, lon=lon, heading=0.0, zone=self.zone, stw=0.0,
                                   sog=0.0, p=0.0, me=0.0, ae=ae, blr=bl, fuel=fuel, lcv=lcv, F=self.F, prop=self.prop,
                                   cond=cond, draft=t_m, trim=trim, cargo=cargo, vid=vid, port=port,
                                   ws=self.wx.ws, hs=0.4, sea_t=sea_t, depth=15.0, sfoc=np.nan, disp=g.displacement(self.v, t_m),
                                   in_dock=extra > 0 and h < extra * 24, remark=remark, rob=self.rob))
            local = self.t + pd.Timedelta(hours=self.zone)
            if local.hour == 12:
                self.reports.append((self.t, "PORT", self.zone))
            self.t += pd.Timedelta(hours=1)
        return True

    def bunker_if_needed(self, port):
        limit = {"Bulk carrier": 1100, "Oil tanker": 800, "Container ship": 1500}[self.v["type"]]
        if self.v["dwt"] > 100000:
            limit = 1500
        if self.rob < limit:
            qty = {"Bulk carrier": 1400.0, "Oil tanker": 1100.0, "Container ship": 2000.0}[self.v["type"]]
            if self.v["dwt"] > 100000:
                qty = 1800.0
            self.lcv = float(self.rng.uniform(40.3, 41.6))
            receive = qty * (1 + self.rng.normal(-0.002, 0.002))
            note = ""
            if self.rng.random() < 0.08:
                receive = qty * self.rng.uniform(0.975, 0.99)
                note = "shortfall"
            self.rob += receive
            self.bunkers.append(dict(vessel=self.name, stem_date=self.t.strftime("%Y-%m-%d"), port=port, grade="VLSFO",
                                     bdn_qty_mt=qty, density_15c=round(float(self.rng.uniform(0.905, 0.955)), 4),
                                     lcv_mj_kg=round(self.lcv, 2), sulphur_pct=round(float(self.rng.uniform(0.38, 0.49)), 2),
                                     received_mt=round(receive, 1), note=note))

    # -------------------------------------------------- sea passage
    def passage(self, frm, to, cond, via, vid, t_m, trim, cargo):
        v, rng, wx = self.v, self.rng, self.wx
        track = Track(frm, to, via)
        disp = g.displacement(v, t_m)
        load = float(np.clip(rng.normal(v["load_mean"], 0.05), 0.30, 0.78))
        if v["type"] == "Container ship":
            load = float(np.clip(rng.normal(v["load_mean"], 0.04), 0.22, 0.55))
        torque_bias = rng.normal(0, 0.005)
        voy_log = rng.normal(0, 0.05)
        s = 0.0
        self.reports.append((self.t, "DEPARTURE", self.zone))
        last_noon = self.t - pd.Timedelta(hours=24)
        sp = None
        sea_t = None
        first = True
        while s < track.length:
            if self.t > END:
                return False
            (lat, lon), heading = track.at(s)
            if self.t.hour % 6 == 0 or sp is None:
                wx.step(lat, self.t)
                if self.t.hour % 6 == 0:
                    hc = wx.hindcast(self.t, lat, lon)
                    hc["vessel"] = self.name
                    self.hindcast.append(hc)
                sea_t = sea_temperature(lat, self.t, rng)
                coastal = s < 60 or track.length - s < 60
                depth = float(rng.uniform(25, 90)) if coastal else float(rng.uniform(200, 5200))
                p_order = load * v["mcr"]
                if wx.hs > 5.0:
                    p_order *= 0.86
                if coastal:
                    p_order *= 0.6
                p_true = p_order * (1 + rng.normal(0, 0.012))
                sea_factor = math.exp(wx.sea_ln)
                F_eff = self.F * self.prop
                psi_w = relative_angle(wx.wdir, heading)
                psi_v = relative_angle(wx.wave_dir, heading)
                sp = g.solve_speed(v, p_true, disp, trim, F_eff, wx.ws, psi_w, wx.hs, depth, t_m, cond, sea_factor)
                load_true = p_true / v["mcr"]
                fault = 1.0
                if self.hidden_active("sfoc", self.t):
                    a, b = self.hidden["sfoc"]
                    fault = 1 + 0.015 + 0.055 * (self.t - a) / (b - a)
                ageing = 1 + 0.004 * (self.t - START).days / 365
                sfoc = g.sfoc_iso(v, load_true) * v["s_in"] * ageing * fault * (1 + rng.normal(0, 0.006))
                # current along the ship's course, in knots
                cur_along = wx.cu * math.sin(math.radians(heading)) + wx.cv * math.cos(math.radians(heading))
                eca = in_eca(lat, lon)
            self.age(1, sea_t)
            dt = 1.0
            sog = max(sp + cur_along, 2.0)
            if s + sog * dt >= track.length:
                dt = (track.length - s) / sog
            lcv = 42.7 if eca else self.lcv
            me = p_true * dt * sfoc / 1e6 * 42.7 / lcv
            ae = v["ae_sea"] / 24 * dt * (1 + rng.normal(0, 0.05))
            bl = (0.9 if sea_t < 8 else 0.0) / 24 * dt
            self.rob -= me + ae + bl
            self.hours.append(dict(t=self.t, dt=dt, at_sea=True, lat=lat, lon=lon, heading=heading, zone=self.zone,
                                   stw=sp, sog=sog, p=p_true, me=me, ae=ae, blr=bl, fuel="MGO" if eca else "VLSFO",
                                   lcv=lcv, F=self.F, prop=self.prop, cond=cond, draft=t_m, trim=trim, cargo=cargo,
                                   vid=vid, port="", ws=wx.ws, wdir=wx.wdir, psi_w=psi_w, hs=wx.hs, psi_v=psi_v,
                                   cur_along=cur_along, sea_t=sea_t, depth=depth, sfoc=sfoc, disp=disp,
                                   torque_bias=torque_bias, voy_log=voy_log, in_dock=False, remark="", rob=self.rob))
            s += sog * dt
            self.t += pd.Timedelta(hours=dt)
            first = False
            if dt < 1.0:
                break
            local = self.t + pd.Timedelta(hours=self.zone)
            if local.hour == 12 and local.minute == 0 and s < track.length - 1 and self.t - last_noon >= pd.Timedelta(hours=20):
                self.reports.append((self.t, "NOON", self.zone))
                last_noon = self.t
                # clock change takes effect for the next day: one hour at a time towards the zone of the position
                target = zone_of(lon)
                if target != self.zone:
                    self.zone += 1 if target > self.zone else -1
        self.reports.append((self.t, "ARRIVAL", self.zone))
        # resume on whole hours in port
        self.t = self.t.ceil("h")
        return True

    # -------------------------------------------------- whole period
    def run(self):
        v, rng = self.v, self.rng
        legs = TRADES[v["trade"]]
        i = int(rng.integers(0, len(legs)))
        frm = legs[i % len(legs)][0]
        self.zone = zone_of(PORTS[frm][1])
        # an opening port stay
        cond0 = legs[i % len(legs)][2]
        t0 = v["td"] * 0.95 if cond0 == "LADEN" else v["tb"]
        self.voyages[f"{self.name[:3].upper()}-000"] = (frm, frm)
        self.port_stay(frm, int(rng.integers(1, 3)), cond0, t0, 0.0, 0, f"{self.name[:3].upper()}-000")
        idle_done = False
        while self.t <= END:
            frm, to, cond, via = legs[i % len(legs)]
            i += 1
            self.voyage_no += 1
            vid = f"{self.name[:3].upper()}-{self.voyage_no:03d}"
            self.voyages[vid] = (frm, to)
            if v["type"] == "Container ship":
                t_m = (v["td"] - rng.uniform(0.6, 2.0)) if cond == "LADEN" else v["tb"] * rng.uniform(1.0, 1.12)
            else:
                t_m = v["td"] * rng.uniform(0.93, 1.00) if cond == "LADEN" else v["tb"] * rng.uniform(0.97, 1.05)
            trim = rng.normal(-0.2, 0.25) if cond == "LADEN" else rng.normal(-2.4, 0.4)
            disp = g.displacement(v, t_m)
            cargo = max(disp - (g.displacement(v, v["td"]) - v["dwt"]) - rng.uniform(1800, 3200), 0) if cond == "LADEN" else 0
            if not self.passage(frm, to, cond, via, vid, t_m, trim, cargo):
                break
            days = int(rng.integers(1, 3)) if v["type"] == "Container ship" else int(rng.integers(2, 5))
            hidden_idle = 0
            if "idle" in self.hidden and not idle_done and self.t >= self.hidden["idle"][0]:
                a, b = self.hidden["idle"]
                hidden_idle = max(0, (b - self.t).days - days)
                idle_done = True
                self.hidden["idle"] = (self.t + pd.Timedelta(days=days), self.t + pd.Timedelta(days=days + hidden_idle))
            # the propeller damage of the hidden events begins at sea and ends at the dry docking
            if not self.port_stay(to, days, cond, t_m, trim, cargo, vid, hidden_idle,
                                  remark="" if hidden_idle == 0 else ""):
                break
            if self.hidden_active("propeller_damage", self.t) and self.prop == 1.0:
                self.prop = 1.04
                self.truth_events.append(dict(vessel=self.name, time_utc=self.t, event="PROPELLER_DAMAGE", port=to,
                                              disclosed=False, F_after=round(self.F, 5)))
        return self
