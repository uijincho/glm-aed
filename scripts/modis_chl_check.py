"""Check Aqua MODIS chlorophyll coverage in the run window and at the sonde matchup dates.

Usage (from the repo root, on Oscar):
    python scripts/modis_chl_check.py

Read only. Uses the same raw daily L3m CHL files as the salton_sea_cnn dataprep notebook
(AQUA_CHL_2_CROPPED, before any reprojection or gap filling).

Prints:
  1. file name, chl variable and its attributes, global metadata (product, algorithm,
     processing version, resolution) of the 2024-06-30 file
  2. daily valid-pixel counts and median chl in 2024-05-18..2024-09-03, by month
  3. nearest-pixel chl at the YSI sonde sites, +-1 day around 2024-06-30 and 2024-08-26/27
Writes: sims/salton_sea/figures/modis_chl_window_coverage.csv (one row per day)
"""
import glob
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

CHL_DIR = "/oscar/data/deeps/private/mfreilic/aglopez/Datasets/AQUA_CHL_2_CROPPED"
WIN = (pd.Timestamp("2024-05-18"), pd.Timestamp("2024-09-03"))
OUT = Path("sims/salton_sea/figures/modis_chl_window_coverage.csv")

# YSI EXO sonde sites (chl_obs_inventory.md)
SITES = {"aqs": (33.4806, -116.047), "ss1": (33.4699, -116.024), "ss2": (33.4765, -116.033),
         "ss3": (33.4835, -116.039), "nasa1": (33.2243, -115.824), "nasa2": (33.1952, -115.801),
         "nasa4": (33.1830, -115.765), "nasa6": (33.1732, -115.727)}
MATCH_DAYS = ["2024-06-29", "2024-06-30", "2024-07-01",
              "2024-08-25", "2024-08-26", "2024-08-27", "2024-08-28"]


def file_date(path):
    """Same convention as the CNN notebook: YYYYMMDD, else YYYYDOY."""
    name = os.path.basename(path)
    m = re.search(r"(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])", name)
    if m:
        return pd.Timestamp(m.group(0))
    m = re.search(r"((?:19|20)\d{2})(\d{3})", name)
    if m:
        return pd.Timestamp(int(m.group(1)), 1, 1) + pd.Timedelta(days=int(m.group(2)) - 1)
    return None


def load_chl(path):
    ds = xr.open_dataset(path)
    var = [v for v in ds.data_vars if "chl" in v.lower() or "chlor" in v.lower()][0]
    return ds, var, ds[var].load()


files = {}
for p in glob.glob(os.path.join(CHL_DIR, "*.nc")):
    d = file_date(p)
    if d is not None:
        files[d] = p
print(f"{len(files)} CHL files in {CHL_DIR}: {min(files).date()} to {max(files).date()}")

# 1. metadata
ref = files.get(pd.Timestamp("2024-06-30")) or files[min(files)]
ds, var, da = load_chl(ref)
print(f"\n== 1. Metadata: {os.path.basename(ref)}")
print(f"variable: {var}  dims: {dict(da.sizes)}  attrs: {dict(da.attrs)}")
print(f"lat {float(ds.lat.min()):.4f}..{float(ds.lat.max()):.4f}  "
      f"lon {float(ds.lon.min()):.4f}..{float(ds.lon.max()):.4f}")
for k in ["title", "product_name", "processing_level", "processing_version", "algorithm",
          "l2_flag_names", "spatialResolution", "map_projection", "temporal_range"]:
    if k in ds.attrs:
        print(f"  {k}: {ds.attrs[k]}")

# 2. coverage in the run window
rows = []
for d in pd.date_range(*WIN, freq="D"):
    if d not in files:
        rows.append(dict(date=d.date(), has_file=False, n_valid=0, n_total=np.nan, median_chl=np.nan))
        continue
    _, _, a = load_chl(files[d])
    v = a.values
    ok = np.isfinite(v)
    rows.append(dict(date=d.date(), has_file=True, n_valid=int(ok.sum()), n_total=v.size,
                     median_chl=float(np.nanmedian(v)) if ok.any() else np.nan))
cov = pd.DataFrame(rows)
print(f"\n== 2. Coverage {WIN[0].date()}..{WIN[1].date()} ({len(cov)} days)")
print(f"days with a file: {cov.has_file.sum()}  | >=1 valid px: {(cov.n_valid > 0).sum()}"
      f"  | >=10 valid px: {(cov.n_valid >= 10).sum()}  | grid px: {cov.n_total.max():.0f}")
cov["month"] = pd.to_datetime(cov.date).dt.month
print(cov.groupby("month").agg(days=("n_valid", "size"),
                                days_valid=("n_valid", lambda x: int((x > 0).sum())),
                                days_10px=("n_valid", lambda x: int((x >= 10).sum())),
                                median_valid_px=("n_valid", "median"),
                                median_chl=("median_chl", "median")).round(2).to_string())
OUT.parent.mkdir(parents=True, exist_ok=True)
cov.drop(columns="month").to_csv(OUT, index=False)

# 3. sonde matchups
print("\n== 3. Nearest-pixel chl (mg/m3) at sonde sites, NaN = no retrieval")
for t in MATCH_DAYS:
    d = pd.Timestamp(t)
    if d not in files:
        print(f"{t}: no file")
        continue
    _, _, a = load_chl(files[d])
    vals = {s: round(float(a.sel(lat=la, lon=lo, method="nearest")), 2) for s, (la, lo) in SITES.items()}
    print(f"{t}  valid px {int(np.isfinite(a.values).sum())}/{a.size}  {vals}")

print(f"\nwrote {OUT}")
