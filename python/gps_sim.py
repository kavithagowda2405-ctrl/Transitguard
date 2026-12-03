"""Simulated GPS track for each simulator log (no hardware needed).
Adds lat, lon, fix, speed_kmh. Writes data/gps_<name>.csv"""
import glob
import os

import numpy as np
import pandas as pd

DATA = os.path.join(os.path.dirname(__file__), "..", "data")
DT = 5  # seconds between readings

# Example waypoints (change to your own route): lat, lon
ROUTE = [(12.2958, 76.6394), (12.5218, 76.8951),
         (12.7217, 77.2810), (12.9716, 77.5946)]
NO_FIX = [(0.45, 0.50)]   # fraction of the trip with no GPS signal (tunnel)


def add_gps(df, seed=0):
    rng = np.random.default_rng(seed)
    n = len(df)
    f = np.linspace(0, 1, n)
    pts = np.array(ROUTE)
    stops = np.linspace(0, 1, len(pts))
    lat = np.interp(f, stops, pts[:, 0])
    lon = np.interp(f, stops, pts[:, 1])

    # speed from the clean track (km/h)
    dy = np.diff(lat, prepend=lat[0]) * 111.0
    dx = np.diff(lon, prepend=lon[0]) * 111.0 * np.cos(np.radians(lat))
    speed = np.sqrt(dx ** 2 + dy ** 2) / (DT / 3600)

    fix = np.ones(n, dtype=int)
    for a, b in NO_FIX:
        fix[(f >= a) & (f < b)] = 0

    out = df.copy()
    out["lat"] = np.where(fix == 1, (lat + rng.normal(0, 2e-5, n)).round(6), np.nan)
    out["lon"] = np.where(fix == 1, (lon + rng.normal(0, 2e-5, n)).round(6), np.nan)
    out["fix"] = fix
    out["speed_kmh"] = np.where(fix == 1, speed.round(1), np.nan)
    return out


if __name__ == "__main__":
    for path in sorted(glob.glob(os.path.join(DATA, "log_*_*.csv"))):
        name = os.path.basename(path)[4:]
        add_gps(pd.read_csv(path)).to_csv(os.path.join(DATA, "gps_" + name), index=False)
    print("GPS files saved in data/")
