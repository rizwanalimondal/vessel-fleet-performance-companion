"""Quality rules for noon reports, and the flag table they produce (Chapter 6)."""
import numpy as np
import pandas as pd

RULES_VERSION = "2026-12-1"


def prepare(reports, ships, bunkers):
    """Reports in time order with the ship data and fuel balance that the rules use."""
    table = reports.sort_values(["vessel", "report_utc"]).reset_index(drop=True)
    table = table.merge(ships[["vessel", "ship_type", "shaft_power_meter"]],
                        on="vessel", how="left", validate="many_to_one")
    by_ship = table.groupby("vessel")
    table["previous_type"] = by_ship["report_type"].shift(1)
    table["rate_t_h"] = table["me_foc_mt"] / table["steaming_hours"]
    table["mean_draught_m"] = (table["draft_fwd_m"] + table["draft_aft_m"]) / 2

    # each delivery is credited to the first port or departure report on or after its date
    stems = bunkers.groupby(["vessel", "stem_date"], as_index=False)["bdn_qty_mt"].sum()
    candidates = table[table["report_type"].isin(["PORT", "DEPARTURE"])]
    credited = pd.merge_asof(stems.sort_values("stem_date"),
                             candidates[["vessel", "report_smt", "report_id"]].sort_values("report_smt"),
                             left_on="stem_date", right_on="report_smt", by="vessel",
                             direction="forward")
    received = credited.groupby("report_id")["bdn_qty_mt"].sum()
    table["bunkered_mt"] = table["report_id"].map(received).fillna(0)
    consumed = table["me_foc_mt"] + table["ae_foc_mt"] + table["blr_foc_mt"]
    tank_change = by_ship["rob_mt"].shift(1) + table["bunkered_mt"] - table["rob_mt"]
    table["gap_mt"] = tank_change - consumed
    return table


def sea_day(t):
    return t["report_type"] == "NOON"


def missing(t):
    return sea_day(t) & t[["rpm", "speed_tw_kn", "me_foc_mt"]].isna().any(axis=1)


def sog_vs_distance(t):
    implied = t["distance_og_nm"] / t["steaming_hours"]
    return sea_day(t) & ((implied - t["speed_og_kn"]).abs() > 0.5)


def speeds_swapped(t):
    hours = t["steaming_hours"]
    crossed = ((t["speed_og_kn"] - t["distance_tw_nm"] / hours).abs() < 0.06) & \
              ((t["speed_tw_kn"] - t["distance_og_nm"] / hours).abs() < 0.06)
    return sea_day(t) & crossed & ((t["speed_og_kn"] - t["speed_tw_kn"]).abs() > 0.15)


def power_zero(t):
    # "yes" in the particulars file, True in the database
    meter = t["shaft_power_meter"].astype(str).str.lower().isin(["yes", "true"])
    return sea_day(t) & meter & (t["shaft_power_kw"] == 0)


def fuel_range(t):
    sea = sea_day(t)
    typical = t.loc[sea].groupby("vessel")["rate_t_h"].median()
    ratio = t["rate_t_h"] / t["vessel"].map(typical)
    return sea & ((ratio < 0.4) | (ratio > 2.0))


def condition_vs_draught(t):
    by_ship = t.groupby("vessel")["mean_draught_m"]
    middle = (by_ship.transform(lambda d: d.quantile(0.05)) + by_ship.transform(lambda d: d.quantile(0.95))) / 2
    expected = np.where(t["mean_draught_m"] > middle, "LADEN", "BALLAST")
    applies = t["ship_type"].isin(["Bulk carrier", "Oil tanker"])
    return sea_day(t) & applies & (t["condition"] != expected)


def draught_spike(t):
    """A draught that differs from both neighbours, which agree with each other."""
    hit = pd.Series(False, index=t.index)
    for column in ["draft_fwd_m", "draft_aft_m"]:
        before = t.groupby("vessel")[column].shift(1)
        after = t.groupby("vessel")[column].shift(-1)
        away = (t[column] - (before + after) / 2).abs() > 0.2
        hit |= away & ((before - after).abs() <= 0.1)
    return sea_day(t) & hit


def rob_step(t):
    """A ROB that opens a fuel gap which the next report closes again."""
    following = t.groupby("vessel")["gap_mt"].shift(-1)
    opposite = np.sign(t["gap_mt"]) != np.sign(following)
    closes = (t["gap_mt"] + following).abs() < 0.5 * t["gap_mt"].abs()
    return (t["gap_mt"].abs() > 10) & (following.abs() > 10) & opposite & closes


def fuel_gap(t):
    """More than 10 t unexplained on a day without bunkers, other than a ROB step."""
    step = rob_step(t)
    after_step = step.groupby(t["vessel"]).shift(1, fill_value=False)
    return (t["gap_mt"].abs() > 10) & (t["bunkered_mt"] == 0) & ~step & ~after_step


def bunker_gap(t):
    """More than 10 t between the delivery note and the change in tank contents."""
    return (t["gap_mt"].abs() > 10) & (t["bunkered_mt"] > 0)


RULES = [
    ("missing", missing, "exclude", "rpm speed_tw_kn me_foc_mt"),
    ("sog_vs_distance", sog_vs_distance, "exclude", "speed_og_kn distance_og_nm"),
    ("speeds_swapped", speeds_swapped, "exclude", "speed_og_kn speed_tw_kn"),
    ("power_zero", power_zero, "exclude", "shaft_power_kw"),
    ("fuel_range", fuel_range, "exclude", "me_foc_mt"),
    ("condition_vs_draught", condition_vs_draught, "exclude", "condition"),
    ("draught_spike", draught_spike, "exclude", "draft_fwd_m draft_aft_m"),
    ("rob_step", rob_step, "query", "rob_mt"),
    ("fuel_gap", fuel_gap, "query", "me_foc_mt ae_foc_mt blr_foc_mt rob_mt"),
    ("bunker_gap", bunker_gap, "query", "rob_mt"),
]


def flag_table(table):
    """One row for each rule that a report fails. The reports themselves are not changed."""
    parts = []
    for name, rule, action, columns in RULES:
        hit = table[rule(table)]
        parts.append(pd.DataFrame({"report_id": hit["report_id"], "revision": hit["revision"],
                                   "rule": name, "action": action, "columns": columns,
                                   "gap_mt": hit["gap_mt"].round(2)}))
    flags = pd.concat(parts, ignore_index=True)
    flags["rules_version"] = RULES_VERSION
    return flags
