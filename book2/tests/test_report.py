import numpy as np
import pandas as pd

from trend import MIN_DAYS, sentence, trend_since

EVENT = pd.Series({"event_type": "DRYDOCK_RECOAT", "port": "Houston", "event_date": pd.Timestamp("2025-01-26")})


def days(slope, n=200, noise=0.5, seed=3):
    """Calm days after the event whose speed loss falls by `slope` points a month, with noise."""
    rng = np.random.default_rng(seed)
    times = EVENT["event_date"] + pd.to_timedelta(np.linspace(1, 500, n), unit="D")
    months = (times - EVENT["event_date"]).days / 30.44
    return pd.DataFrame({"report_utc": times, "speed_loss_pct": -slope * months + rng.normal(0, noise, n)})


def test_a_clear_trend_is_reported_with_its_interval():
    t = trend_since(days(0.2), EVENT["event_date"])
    assert t["low"] < -0.2 < t["high"] < 0
    assert sentence("MT Test", EVENT, t).startswith("MT Test: speed loss increasing since the dry dock at Houston")


def test_no_trend_is_reported_as_none_detectable():
    t = trend_since(days(0.0), EVENT["event_date"])
    assert "no trend in speed loss detectable" in sentence("MT Test", EVENT, t)


def test_too_few_days_gives_no_number():
    t = trend_since(days(0.2, n=MIN_DAYS - 1), EVENT["event_date"])
    assert np.isnan(t["slope"])
    assert sentence("MT Test", EVENT, t) == ("MT Test: too few calm days since the dry dock at Houston "
                                            f"in January 2025 to estimate a trend ({MIN_DAYS - 1} days).")


def test_an_apparent_improvement_is_reported_as_a_data_question():
    t = trend_since(days(-0.2), EVENT["event_date"])
    assert "apparently decreasing" in sentence("MT Test", EVENT, t)
