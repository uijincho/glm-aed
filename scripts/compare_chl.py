"""Compare GLM-AED surface chlorophyll with MODIS 8-day lake medians and the EXO sonde dates.

Usage (from the repo root):
    python scripts/compare_chl.py            # on Oscar: model + MODIS + sonde
    python scripts/compare_chl.py --no-modis # anywhere: model + sonde only
    GLM_OUT=output_shallow python scripts/compare_chl.py   # other run dir; outputs get a _shallow suffix

MODIS (modis_chl_assessment.md): Aqua L3m DAY chlor_a, per-day median over valid pixels,
day kept if >= 5 valid pixels, binned to 8-day windows (median of kept days), log10.
Timing and direction only: no bias/RMSE against MODIS (OCI is biased in turbid brine).
Sonde: EXO factory chl (ug/L), 2024 sites near 2-2.5 m, order-of-magnitude check only.

Model: PHY_tchla (ug/L) in the top layer; daily mean and the 13:00 PST value (~Aqua overpass).
Outputs: sims/salton_sea/figures/fig_chl_compare.png, metrics_chl.csv
"""
import glob
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sims/salton_sea"
FIG = SIM / "figures"
CHL_DIR = "/oscar/data/deeps/private/mfreilic/aglopez/Datasets/AQUA_CHL_2_CROPPED"
WIN = (pd.Timestamp("2024-05-18"), pd.Timestamp("2024-09-03"))
MIN_PX = 5
GLM_OUT = os.environ.get("GLM_OUT", "output")
SFX = GLM_OUT.replace("output", "")

# EXO sonde chl (ug/L) in the run window, ~2-2.5 m (chl_obs_inventory.md)
SONDE = pd.DataFrame({
    "date": pd.to_datetime(["2024-06-30"] * 3 + ["2024-08-26"] * 4 + ["2024-08-27"] * 4),
    "site": ["aqs 0.5 m", "aqs 1.5 m", "aqs 2.0 m", "aqs", "ss1", "ss2", "ss3",
             "nasa1", "nasa2", "nasa4", "nasa6"],
    "chl": [33, 36, 51, 50.5, 10.4, 16.3, 29.2, 23.4, 30.2, 12.2, 16.4]})

# ---- model surface chl
ds = xr.open_dataset(SIM / GLM_OUT / "output.nc", decode_times=False)
if "PHY_tchla" not in ds:
    sys.exit("PHY_tchla is not in output.nc: run the phytoplankton AED config first.")
t0 = pd.Timestamp(ds["time"].attrs["units"].split("since")[1].strip())
mtime = t0 + pd.to_timedelta(ds["time"].values, unit="h")
ns = ds["NS"].values.astype(int).ravel()
chl = ds["PHY_tchla"].values[:, :, 0, 0]
surf = pd.Series([chl[t, ns[t] - 1] for t in range(len(ns))], index=mtime)
daily = surf.resample("D").mean()
noon = surf[surf.index.hour == 13].resample("D").mean()

# ---- MODIS 8-day lake medians
modis = None
if "--no-modis" not in sys.argv and os.path.isdir(CHL_DIR):
    rows = []
    for p in glob.glob(os.path.join(CHL_DIR, "*.nc")):
        m = re.search(r"(20\d{2})(\d{2})(\d{2})", os.path.basename(p))
        if not m:
            continue
        d = pd.Timestamp("-".join(m.groups()))
        if not WIN[0] <= d <= WIN[1]:
            continue
        f = xr.open_dataset(p)
        v = [k for k in f.data_vars if "chl" in k.lower()][0]
        a = f[v].values.ravel()
        a = a[np.isfinite(a) & (a > 0)]
        rows.append(dict(date=d, n_px=a.size, med=np.median(a) if a.size else np.nan))
    md = pd.DataFrame(rows).set_index("date").sort_index()
    md = md[md.n_px >= MIN_PX]
    bins = pd.date_range(WIN[0], WIN[1] + pd.Timedelta(days=8), freq="8D")
    md["bin"] = pd.cut(md.index, bins, right=False, labels=bins[:-1])
    modis = md.groupby("bin", observed=True).agg(modis=("med", "median"), n_days=("med", "size"))
    modis.index = pd.to_datetime(modis.index) + pd.Timedelta(days=4)      # bin centre
elif "--no-modis" not in sys.argv:
    print(f"MODIS dir not found ({CHL_DIR}); model + sonde only.")

# ---- metrics
out = []
if modis is not None and len(modis):
    mb = noon.reindex(pd.date_range(WIN[0], WIN[1])).to_frame("model")
    mb["bin"] = pd.cut(mb.index, pd.date_range(WIN[0], WIN[1] + pd.Timedelta(days=8), freq="8D"),
                       right=False)
    mbin = mb.groupby("bin", observed=True)["model"].median()
    mbin.index = [iv.left + pd.Timedelta(days=4) for iv in mbin.index]
    j = modis.join(mbin.rename("model"), how="inner").dropna()
    rho = j["modis"].rank().corr(j["model"].rank()) if len(j) > 2 else np.nan
    print(j.round(2).to_string())
    print(f"Spearman rho (8-day bins, n={len(j)}): {rho:.2f}")
    out.append(dict(metric="spearman_rho_8day", n=len(j), value=round(rho, 3)))
    j.to_csv(FIG / f"chl_8day_bins{SFX}.csv")
for _, r in SONDE.iterrows():
    out.append(dict(metric=f"sonde {r.date.date()} {r.site}", n=1,
                    value=f"obs {r.chl} / model {daily.get(r.date, np.nan):.1f}"))
pd.DataFrame(out).to_csv(FIG / f"metrics_chl{SFX}.csv", index=False)
print(pd.DataFrame(out).to_string(index=False))

# ---- plot (log y)
fig, ax = plt.subplots(figsize=(10, 4.5))
ax.plot(daily.index, daily.values, color="tab:green", lw=1.5, label="GLM-AED surface, daily mean")
ax.plot(noon.index, noon.values, color="tab:green", lw=0.8, ls=":", label="GLM-AED surface, 13:00")
if modis is not None and len(modis):
    ax.plot(modis.index, modis["modis"], "o-", color="tab:blue",
            label=f"MODIS chlor_a, 8-day lake median (>= {MIN_PX} px/day)")
ax.scatter(SONDE.date, SONDE.chl, marker="x", color="k", zorder=3, label="EXO sonde (approx.)")
ax.set_yscale("log")
ax.set_ylabel("Chl-a (ug/L, mg/m3)")
ax.set_xlim(*WIN)
ax.set_title(f"Surface chlorophyll ({GLM_OUT}): GLM-AED vs MODIS and sonde (timing check, not calibration)")
ax.legend(fontsize=8, loc="lower left")
fig.tight_layout()
FIG.mkdir(exist_ok=True)
fig.savefig(FIG / f"fig_chl_compare{SFX}.png", dpi=150)
print(f"wrote {FIG / f'fig_chl_compare{SFX}.png'}")
