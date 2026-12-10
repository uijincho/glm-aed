"""Diurnal DO cycle: model vs miniDOT, both columns.

Run after compare.py OXY_oxy for GLM_OUT=output and output_shallow (reads figures/series_OXY_oxy*.csv).
Per sensor: mean hour-of-day composite (PST), hour of max/min, amplitude (max-min of composite),
and lag = shift (h, -12..12) maximising cross-correlation of the detrended hourly series
(detrend = minus 24 h centred rolling mean). lag > 0: model peaks later than obs.
Outputs: figures/diurnal_OXY_oxy.csv, figures/fig_OXY_oxy_diurnal.png
Usage: python scripts/diurnal.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FIG = Path(__file__).resolve().parents[1] / "sims/salton_sea/figures"
RUNS = {"12 m column": "series_OXY_oxy.csv", "2.5 m column": "series_OXY_oxy_shallow.csv"}

def anom(x):
    return x - x.rolling(24, center=True, min_periods=18).mean()

rows, comps = [], {}
for col, f in RUNS.items():
    d = pd.read_csv(FIG / f, header=[0, 1], index_col=0, parse_dates=True)
    for h in d["obs"].columns:
        o, m = d["obs"][h], d["model"][h]
        ok = o.notna() & m.notna()
        o, m = o[ok], m[ok]
        co, cm = o.groupby(o.index.hour).mean(), m.groupby(m.index.hour).mean()
        comps[(col, h)] = (co, cm)
        ao, am = anom(o.asfreq("h")), anom(m.asfreq("h"))
        lags = range(-12, 13)
        r = [ao.corr(am.shift(-k)) for k in lags]
        k = list(lags)[int(np.nanargmax(r))]
        rows.append(dict(column=col, sensor_hab_m=h,
                         obs_hmax=int(co.idxmax()), model_hmax=int(cm.idxmax()),
                         obs_hmin=int(co.idxmin()), model_hmin=int(cm.idxmin()),
                         obs_amp=round(co.max() - co.min(), 2), model_amp=round(cm.max() - cm.min(), 2),
                         lag_h=k, r_at_lag=round(np.nanmax(r), 2), r_lag0=round(r[12], 2)))
res = pd.DataFrame(rows)
res.to_csv(FIG / "diurnal_OXY_oxy.csv", index=False)
print(res.to_string(index=False))

fig, ax = plt.subplots(1, 2, figsize=(10, 4.6), sharey=True)
for a, col in zip(ax, RUNS):
    for h, c in zip(sorted({k[1] for k in comps}, reverse=True), plt.cm.viridis(np.linspace(0, 0.85, 4))):
        co, cm = comps[(col, h)]
        nz = lambda x: (x - x.mean()) / (x.max() - x.min())      # shape only; amplitudes in the csv
        a.plot(co.index, nz(co).values, color=c, lw=1.5, label=f"{h} m obs")
        a.plot(cm.index, nz(cm).values, color=c, lw=1.5, ls="--", label=f"{h} m model")
    a.set_title(col, loc="left", fontsize=10)
    a.set_xlabel("Hour of day (PST)")
    a.set_xticks(range(0, 24, 3))
ax[0].set_ylabel("DO, scaled to own range (-)")
hl = ax[0].get_legend_handles_labels()
fig.legend(*hl, loc="lower center", ncol=4, fontsize=7, frameon=False, title="Sensor height above bottom (solid obs, dashed model)", title_fontsize=7)
fig.suptitle("Diurnal DO cycle (shape): model vs miniDOT", x=0.01, ha="left")
fig.tight_layout(rect=(0, 0.17, 1, 1))
fig.savefig(FIG / "fig_OXY_oxy_diurnal.png", dpi=150)
print("wrote", FIG / "fig_OXY_oxy_diurnal.png")
