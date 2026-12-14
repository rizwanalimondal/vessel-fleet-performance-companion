"""Exercise 11.3: the peak of each episode of MV Puffin's hull CUSUM, to rank its alarms."""
import pandas as pd

from monitor import hull_statistic
from scoring import hull_resets


def cusum_episodes(z, times, k=0.5, h=7.0, side="lower", resets=()):
    """Episodes of a one-sided CUSUM that crossed h: the statistic is not reset at an alarm but
    allowed to run on until it returns to zero, and its largest value in the episode is recorded."""
    sign = -1.0 if side == "lower" else 1.0
    resets = sorted(pd.to_datetime(list(resets)))
    episodes, s, start, peak, peak_time, alarm_time, next_reset = [], 0.0, None, 0.0, None, None, 0

    def close(end):
        if alarm_time is not None:
            episodes.append({"onset": start, "alarm": alarm_time, "peak": round(peak, 1),
                             "peak_time": peak_time, "end": end})

    for value, time in zip(z, times):
        while next_reset < len(resets) and time >= resets[next_reset]:
            close(time)
            s, start, peak, alarm_time = 0.0, None, 0.0, None
            next_reset += 1
        s = max(0.0, s + sign * value - k)
        if s == 0.0:
            close(time)
            start, peak, alarm_time = time, 0.0, None
            continue
        if s > peak:
            peak, peak_time = s, time
        if s > h and alarm_time is None:
            alarm_time = time
    close(times.iloc[-1])
    return pd.DataFrame(episodes)


series = hull_statistic("Puffin")
episodes = cusum_episodes(series["z"].to_numpy(), series["time"], resets=hull_resets("Puffin"))
episodes["days_above_zero"] = (episodes["end"] - episodes["onset"]).dt.days
for column in ["onset", "alarm", "peak_time", "end"]:
    episodes[column] = episodes[column].dt.date
print(episodes.sort_values("peak", ascending=False).to_string(index=False))
