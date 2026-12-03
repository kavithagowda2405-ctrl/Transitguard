import csv
import glob
import os

import numpy as np
import pandas as pd

LOW, HIGH = 2.0, 8.0
DT = 5                      # seconds between readings
HORIZON_S = 600             # warn if predicted time to limit < 10 min
DEBOUNCE = 3                # consecutive raw alerts needed
MA_WINDOW = 36              # moving average: 36 readings = 3 min
SLOPE_WINDOW = 12           # linear extrapolation: last 12 readings = 1 min
HOLD_S = 180                # door-aware hold after the lid closes
DOOR_MAX_S = 120            # lid open longer than this is never ignored
FALSE_WINDOW_S = 1800       # payload must stay in range this long after an alert

HERE = os.path.dirname(__file__)
DATA = os.path.join(HERE, "..", "data")
DOCS = os.path.join(HERE, "..", "docs")

METHODS = [
    "1 Air threshold",
    "2 Moving average",
    "3 Linear extrapolation",
    "4 Model (no door logic)",
    "5 Model (door-aware)",
]


def outside(x):
    return (x < LOW) | (x > HIGH)


def debounce(raw, n=DEBOUNCE):
    raw = np.asarray(raw, dtype=bool)
    out = np.zeros(len(raw), dtype=bool)
    run = 0
    for i, r in enumerate(raw):
        run = run + 1 if r else 0
        out[i] = run >= n
    return out


def door_state(door):
    """Return (open_now, seconds_since_close, seconds_open_so_far)."""
    door = np.asarray(door).astype(int)
    n = len(door)
    since_close = np.full(n, 1e9)
    open_for = np.zeros(n)
    last_close, opened = None, 0
    for i in range(n):
        if door[i]:
            opened += DT
            open_for[i] = opened
        else:
            if i > 0 and door[i - 1]:
                last_close = i
            opened = 0
        if last_close is not None and not door[i]:
            since_close[i] = (i - last_close) * DT
    return door.astype(bool), since_close, open_for


def raw_alerts(df):
    air = df["t_air"].to_numpy()
    est = df["t_est"].to_numpy()
    ttl = pd.to_numeric(df["ttl_s"], errors="coerce").to_numpy()
    n = len(df)

    # 1. air threshold
    m1 = outside(air)

    # 2. moving average of the air probe
    ma = pd.Series(air).rolling(MA_WINDOW, min_periods=1).mean().to_numpy()
    m2 = outside(ma)

    # 3. linear extrapolation of the recent air slope
    m3 = np.zeros(n, dtype=bool)
    steps = HORIZON_S / DT
    for i in range(n):
        lo = max(0, i - SLOPE_WINDOW + 1)
        if i - lo >= 2:
            slope = np.polyfit(np.arange(lo, i + 1), air[lo:i + 1], 1)[0]
            pred = air[i] + slope * steps
            m3[i] = outside(pred) or outside(air[i])
        else:
            m3[i] = outside(air[i])

    # 4. payload model, no door logic
    ttl_warn = (~np.isnan(ttl)) & (ttl < HORIZON_S)
    m4 = outside(est) | ttl_warn

    # 5. payload model with door-aware hold
    is_open, since_close, open_for = door_state(df["door"].to_numpy())
    held = is_open | (since_close < HOLD_S)
    m5 = outside(est) | (ttl_warn & ~held) | (open_for > DOOR_MAX_S)

    return [m1, m2, m3, m4, m5]


def score_run(df, alert):
    pay = df["t_pay"].to_numpy()
    out = outside(pay)
    cross = int(np.argmax(out)) if out.any() else None

    starts = [i for i in range(len(alert))
              if alert[i] and (i == 0 or not alert[i - 1])]
    window = int(FALSE_WINDOW_S / DT)
    false_alarms = sum(1 for s in starts if not out[s:s + window].any())

    missed, lead = 0, None
    if cross is not None:
        before = np.flatnonzero(alert[:cross + 1])
        if len(before) == 0:
            missed = 1
        else:
            lead = (cross - before[0]) * DT
    return dict(crossing=cross is not None, false_alarms=false_alarms,
                missed=missed, lead_s=lead)


def main():
    files = sorted(glob.glob(os.path.join(DATA, "log_*_*.csv")))
    rows = []
    for path in files:
        name = os.path.basename(path)[4:-4]          # e.g. door_0
        scenario = name.rsplit("_", 1)[0]
        df = pd.read_csv(path)
        for method, raw in zip(METHODS, raw_alerts(df)):
            res = score_run(df, debounce(raw))
            res.update(run=name, scenario=scenario, method=method)
            rows.append(res)
    detail = pd.DataFrame(rows)

    summary = []
    for method in METHODS:
        d = detail[detail.method == method]
        leads = d["lead_s"].dropna()
        summary.append(dict(
            method=method,
            runs=len(d),
            runs_with_crossing=int(d["crossing"].sum()),
            false_alarms=int(d["false_alarms"].sum()),
            missed_alarms=int(d["missed"].sum()),
            mean_lead_min=round(leads.mean() / 60, 1) if len(leads) else "",
        ))
    summary = pd.DataFrame(summary)

    os.makedirs(DOCS, exist_ok=True)
    summary.to_csv(os.path.join(DOCS, "alarm_comparison.csv"), index=False)
    detail.drop(columns=["crossing"]).to_csv(
        os.path.join(DOCS, "alarm_comparison_by_run.csv"), index=False)
    print(summary.to_string(index=False))
    return summary, detail


if __name__ == "__main__":
    main()