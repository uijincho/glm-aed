"""Compare GLM output with the miniDOT mooring, sensor by sensor.

Usage (from the repo root):
    python scripts/compare.py temp                 # temperature, step 5a
    python scripts/compare.py OXY_oxy              # dissolved oxygen, step 6 (mmol/m3 -> mg/L)
    python scripts/compare.py OXY_oxy 0.6          # sensitivity: obs x 0.6 (if obs were NOT salinity-corrected)
    GLM_OUT=output_shallow python scripts/compare.py OXY_oxy   # other run dir; outputs get a _shallow suffix

miniDOT DO is taken as salinity-corrected (Dryad M1 2025 file: DO + AOU = 4.2-5.2 mg/L,
the S~72 saturation). The 2024 file has no AOU, so that is inferred (VERIFY).

Inputs:  sims/salton_sea/output/output.nc, data/observations/miniDOT_interpolated.nc,
         data/forcing/depth.nc
Outputs: sims/salton_sea/figures/fig_<var>_compare.png, metrics_<var>.csv

Conventions (see RUN_LOG.md):
  * miniDOT `depth` = sensor height above bottom (m); its time stamps are UTC
    (top-sensor temperature peaks at 01 UTC = 17 PST), so they are shifted to PST (-8 h).
  * The mooring sits in ~2.5 m of water (depth.nc), the model column is ~12 m deep.
    Sensors are compared at their DEPTH BELOW THE SURFACE:
    depth_below_surface(t) = mooring water depth(t) - height above bottom.
  * GLM output time = hours since the start, in model time (PST, timezone = -8).
"""
import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sims/salton_sea"
OBS_TZ_SHIFT = pd.Timedelta(hours=-8)          # UTC -> PST
O2_MMOL_TO_MGL = 0.032

var = sys.argv[1] if len(sys.argv) > 1 else "temp"
OBS_FACTOR = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
GLM_OUT = os.environ.get("GLM_OUT", "output")
tag = var if OBS_FACTOR == 1.0 else f"{var}_obsx{OBS_FACTOR:g}"
if GLM_OUT != "output":
    tag += GLM_OUT.replace("output", "")
obs_var, label, scale = {"temp": ("temp", "Temperature (\u00b0C)", 1.0),
                         "OXY_oxy": ("O2", "DO (mg/L)", O2_MMOL_TO_MGL)}[var]

# ---- observations: hourly means, PST
mo = xr.open_dataset(ROOT / "data/observations/miniDOT_interpolated.nc")
hab = mo["depth"].values                                     # heights above bottom
obs = mo[obs_var].to_pandas().T                              # time x sensor
obs.index = obs.index + OBS_TZ_SHIFT
obs = obs.resample("h").mean() * OBS_FACTOR
wd = xr.open_dataset(ROOT / "data/forcing/depth.nc")["depth"].to_series()
wd.index = wd.index + OBS_TZ_SHIFT                           # assume same clock as miniDOT (VERIFY)
wd = wd.resample("h").mean().reindex(obs.index).interpolate(limit_direction="both")

# ---- model
ds = xr.open_dataset(SIM / GLM_OUT / "output.nc", decode_times=False)
if var not in ds:
    sys.exit(f"{var} is not in output.nc: run the AED config (step 5b) first.")
t0 = pd.Timestamp(ds["time"].attrs["units"].split("since")[1].strip())
mtime = t0 + pd.to_timedelta(ds["time"].values, unit="h")
z = ds["z"].values[:, :, 0, 0]                               # layer-top heights above bottom
v = ds[var].values[:, :, 0, 0] * scale
ns = ds["NS"].values.astype(int)

common = obs.index.intersection(mtime)
mi = pd.Index(mtime).get_indexer(common)
model = pd.DataFrame(index=common, columns=hab, dtype=float)
for i, t in zip(mi, common):
    zt, vt = z[i, :ns[i]], v[i, :ns[i]]
    level = zt[-1]
    for h in hab:
        target = level - (wd.loc[t] - h)                     # height in the model column
        k = np.searchsorted(zt, target)
        if 0 <= k < ns[i]:
            model.loc[t, h] = vt[k]
obs = obs.loc[common]

# ---- metrics
rows = []
for h in hab:
    ok = obs[h].notna() & model[h].notna()
    d = model.loc[ok, h] - obs.loc[ok, h]
    rows.append({"height_above_bottom_m": h,
                 "depth_below_surface_day1_m": round(float(wd.iloc[0] - h), 2),
                 "n_hours": int(ok.sum()), "bias": d.mean(), "rmse": np.sqrt((d ** 2).mean()),
                 "obs_mean": obs.loc[ok, h].mean(), "model_mean": model.loc[ok, h].mean()})
met = pd.DataFrame(rows).round(3)
out = SIM / "figures"
out.mkdir(exist_ok=True)
met.to_csv(out / f"metrics_{tag}.csv", index=False)
pd.concat({"obs": obs, "model": model}, axis=1).to_csv(out / f"series_{tag}.csv")  # hourly matched pairs (PST)
print(met.to_string(index=False))

# ---- plot: one panel per sensor (top first) + top-minus-bottom difference
order = sorted(hab, reverse=True)
NAME = {"temp": "Temperature", "OXY_oxy": "DO"}[var]
COL = " (2.5 m column)" if GLM_OUT == "output_shallow" else (" (12 m column)" if GLM_OUT == "output" else f" ({GLM_OUT})")
fig, ax = plt.subplots(len(order) + 1, 1, figsize=(10, 1.9 * (len(order) + 1)), sharex=True)
for a, h in zip(ax, order):
    a.plot(obs.index, obs[h], lw=0.8, color="k", label="Observed (miniDOT)")
    a.plot(model.index, model[h], lw=0.8, color="tab:red", label="Model (GLM-AED)")
    r = met.set_index("height_above_bottom_m").loc[h]
    a.set_title(f"{h} m above bottom", fontsize=9, loc="left")
    a.set_title(f"bias {r.bias:+.2f}, RMSE {r.rmse:.2f}", fontsize=8, loc="right")
    a.set_ylabel(label, fontsize=8)
top, bot = order[0], order[-1]
ax[-1].plot(obs.index, obs[top] - obs[bot], lw=0.8, color="k")
ax[-1].plot(model.index, model[top] - model[bot], lw=0.8, color="tab:red")
ax[-1].axhline(0, c="grey", lw=0.5)
ax[-1].set_title("Top minus bottom sensor", fontsize=9, loc="left")
ax[-1].set_ylabel("\u0394 " + label, fontsize=8)
ax[-1].set_xlabel("2024 (PST)")
ax[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
h_, l_ = ax[0].get_legend_handles_labels()
fig.legend(h_, l_, loc="upper right", ncol=2, fontsize=8, frameon=False)
fig.suptitle(f"{NAME}: model vs miniDOT{COL}", x=0.01, ha="left", fontsize=11)
plt.tight_layout(rect=(0, 0, 1, 0.97))
fig.savefig(out / f"fig_{tag}_compare.png", dpi=150)
print("wrote", out / f"fig_{tag}_compare.png")
