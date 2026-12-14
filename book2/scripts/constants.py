"""Regulatory constants held in a file, each with the period it applies to and its source (Chapter 14)."""
import pandas as pd

CONSTANTS = "reference/regulatory_constants.csv"
OPEN_ENDED = pd.Timestamp("2200-12-31")


def load_constants(path=CONSTANTS):
    table = pd.read_csv(path, parse_dates=["applies_from", "applies_to"])
    table["applies_to"] = table["applies_to"].fillna(OPEN_ENDED)  # an empty end date means "until further notice"
    return table


def constant(table, name, on):
    """The value of a constant for a date in the period of operation; exactly one row must apply."""
    on = pd.Timestamp(on)
    rows = table[(table["name"] == name) & (table["applies_from"] <= on) & (on <= table["applies_to"])]
    if len(rows) != 1:
        raise LookupError(f"{len(rows)} values of {name} apply on {on:%Y-%m-%d}")
    return rows["value"].iloc[0]


def overlaps(table):
    """Pairs of rows for the same constant whose periods overlap."""
    rows = table.reset_index()
    pairs = rows.merge(rows, on="name", suffixes=("", "_2"))
    return pairs[(pairs["index"] < pairs["index_2"]) & (pairs["applies_from"] <= pairs["applies_to_2"])
                 & (pairs["applies_from_2"] <= pairs["applies_to"])]
