"""Bounded sensitivity sweep: zooplankton grazing x dino growth, 2.5 m column (glm3_shallow.nml).

Usage (from the repo root):
    python scripts/sweep.py                       # Oscar: GLM = ~/opt/glmbundle/glm, MODIS rho included
    GLM=/path/to/glm python scripts/sweep.py      # other GLM binary
Each run is a copy of sims/salton_sea in sims/salton_sea/sweep/<name>/ (gitignored).
Writes sims/salton_sea/figures/sweep_results.csv (one row per run).

Swept (all others = LA / starter values, see RUN_LOG.md):
  Rgrz_zoo  zoo01 max grazing rate (/d)          LA 1.1
  Kgrz_zoo  zoo01 grazing half-saturation (mmol C/m3)  LA 41.7
  R_growth  dino max growth rate (/d)            LA 'green' 0.7

Scores:
  sonde_lrmse   RMSE of log10(model daily surface chl) vs 11 EXO sonde values (06-30, 08-26/27)
  sonde_lrmse_m1  same, north-shore sites near M1 only (aqs, ss1-3)
  modis_rho     Spearman rho, 8-day MODIS lake medians vs model 13:00 surface chl (Oscar only)
  modis_rho_m1  same, MODIS pixels within +-0.06 deg of M1
  do_rmse       mean DO RMSE over the 4 miniDOT sensors (mg/L)
  do_range      median daily DO range at the top sensor depth (obs ~15 mg/L)
  hyp_pct       % hours bottom sensor < 2 mg/L (obs 43 %)
"""
import glob
import itertools
import os
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sims/salton_sea"
OUT = SIM / "sweep"
GLM = os.environ.get("GLM", os.path.expanduser("~/opt/glmbundle/glm"))
CHL_DIR = "/oscar/data/deeps/private/mfreilic/aglopez/Datasets/AQUA_CHL_2_CROPPED"
WIN = (pd.Timestamp("2024-05-18"), pd.Timestamp("2024-09-03"))
TZ = pd.Timedelta(hours=-8)

GRID = {"Rgrz_zoo": [0.0, 0.1, 0.25, 0.5, 1.1],
        "Kgrz_zoo": [41.7, 150.0],
        "R_growth": [0.7, 1.4, 2.1]}

SONDE = pd.DataFrame({"date": pd.to_datetime(["2024-06-30"] * 3 + ["2024-08-26"] * 4 + ["2024-08-27"] * 4),
                      "chl": [33, 36, 51, 50.5, 10.4, 16.3, 29.2, 23.4, 30.2, 12.2, 16.4]})
SONDE["near_m1"] = [True] * 7 + [False] * 4      # aqs, ss1-3 (~7-8 km from M1); nasa = south basin
M1, M1_WIN = (33.408, -116.033), 0.06             # M1 from site map (VERIFY)

# ---- observations (same conventions as compare.py)
mo = xr.open_dataset(ROOT / "data/observations/miniDOT_interpolated.nc")
hab = mo["depth"].values
obs = mo["O2"].to_pandas().T
obs.index = obs.index + TZ
obs = obs.resample("h").mean()
wd = xr.open_dataset(ROOT / "data/forcing/depth.nc")["depth"].to_series()
wd.index = wd.index + TZ
wd = wd.resample("h").mean().reindex(obs.index).interpolate(limit_direction="both")


def modis_8day():
    if not os.path.isdir(CHL_DIR):
        return None
    rows = []
    for p in glob.glob(os.path.join(CHL_DIR, "*.nc")):
        m = re.search(r"(20\d{2})(\d{2})(\d{2})", os.path.basename(p))
        if not m:
            continue
        d = pd.Timestamp("-".join(m.groups()))
        if WIN[0] <= d <= WIN[1]:
            f = xr.open_dataset(p)
            a = f[[k for k in f.data_vars if "chl" in k.lower()][0]].values.ravel()
            a = a[np.isfinite(a) & (a > 0)]
            w = f[[k for k in f.data_vars if "chl" in k.lower()][0]]
            w = w.where((abs(w.lat - M1[0]) <= M1_WIN) & (abs(w.lon - M1[1]) <= M1_WIN)).values.ravel()
            w = w[np.isfinite(w) & (w > 0)]
            rows.append((d, np.median(a) if a.size >= 5 else np.nan, np.median(w) if w.size >= 2 else np.nan))
    s = pd.DataFrame(rows, columns=["date", "lake", "m1"]).set_index("date").sort_index()
    return s.groupby((s.index - WIN[0]).days // 8).median()


MODIS = modis_8day()


def set_par(text, key, col, value, sep):
    """Replace column `col` (0-based) of the row starting with key."""
    out = []
    for line in text.splitlines():
        if re.match(rf"\s*'?{re.escape(key)}'?\s*[,=]", line):
            head, vals = re.split(r"[,=]", line, maxsplit=1)
            v = [x.strip() for x in vals.split(",")]
            v[col] = str(value)
            line = f"{head}{sep} " + ", ".join(v)
        out.append(line)
    return "\n".join(out) + "\n"


def run(name, rgrz, kgrz, rgrow):
    d = OUT / name
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    shutil.copy(SIM / "glm3_shallow.nml", d / "glm3.nml")
    shutil.copytree(SIM / "aed", d / "aed")
    os.symlink(SIM / "bcs", d / "bcs")
    z = (d / "aed/aed_zoop_pars.nml").read_text()
    z = set_par(z, "zoop_param%Rgrz_zoo", 0, rgrz, " =")
    z = set_par(z, "zoop_param%Kgrz_zoo", 0, kgrz, " =")
    (d / "aed/aed_zoop_pars.nml").write_text(z)
    p = (d / "aed/aed_phyto_pars.csv").read_text()
    (d / "aed/aed_phyto_pars.csv").write_text(set_par(p, "R_growth", 1, rgrow, ","))   # col 1 = dino
    r = subprocess.run([GLM, "--nml", "glm3.nml"], cwd=d, capture_output=True, text=True)
    (d / "run.log").write_text(r.stdout + r.stderr)
    return d / "output_shallow/output.nc" if "Run Complete" in r.stdout else None


def score(nc):
    ds = xr.open_dataset(nc, decode_times=False)
    t0 = pd.Timestamp(ds["time"].attrs["units"].split("since")[1].strip())
    mt = t0 + pd.to_timedelta(ds["time"].values, unit="h")
    ns = ds["NS"].values.astype(int).ravel()
    zz = ds["z"].values[:, :, 0, 0]
    chl = ds["PHY_tchla"].values[:, :, 0, 0]
    oxy = ds["OXY_oxy"].values[:, :, 0, 0] * 0.032
    surf = pd.Series([chl[t, ns[t] - 1] for t in range(len(ns))], index=mt)
    daily = surf.resample("D").mean()
    m = np.log10(daily.reindex(SONDE.date).clip(lower=0.01).values)
    e = m - np.log10(SONDE.chl.values)
    res = {"sonde_lrmse": np.sqrt(np.mean(e ** 2)), "sonde_lrmse_m1": np.sqrt(np.mean(e[SONDE.near_m1.values] ** 2)),
           "chl_0630": daily.get(pd.Timestamp("2024-06-30")), "chl_0826": daily.get(pd.Timestamp("2024-08-26")),
           "chl_max": daily.max(), "days_chl_gt5_pct": 100 * (daily > 5).mean(),
           "zoo_max": float(np.nanmax(ds["ZOO_zoo01"].values)) if "ZOO_zoo01" in ds else np.nan,
           "salt_end": float(ds["salt"].values[-1, ns[-1] - 1, 0, 0])}
    if MODIS is not None:
        noon = surf[surf.index.hour == 13]
        mb = noon.groupby((noon.index.normalize() - WIN[0]).days // 8).median()
        for col, key in [("lake", "modis_rho"), ("m1", "modis_rho_m1")]:
            j = pd.concat([MODIS[col].rename("modis"), mb.rename("model")], axis=1).dropna()
            res[key] = j.modis.rank().corr(j.model.rank()) if len(j) > 2 else np.nan
    # DO at sensors (depth below surface = water depth - height above bottom)
    common = obs.index.intersection(mt)
    mi = pd.Index(mt).get_indexer(common)
    mod = pd.DataFrame(index=common, columns=hab, dtype=float)
    for i, t in zip(mi, common):
        zt, vt = zz[i, :ns[i]], oxy[i, :ns[i]]
        for h in hab:
            k = np.searchsorted(zt, zt[-1] - (wd.loc[t] - h))
            if 0 <= k < ns[i]:
                mod.loc[t, h] = vt[k]
    o = obs.loc[common]
    res["do_rmse"] = np.mean([np.sqrt(((mod[h] - o[h]) ** 2).mean()) for h in hab])
    top, bot = hab.max(), hab.min()
    res["do_range"] = mod[top].resample("D").agg(lambda x: x.max() - x.min()).median()
    res["hyp_pct"] = 100 * (mod[bot] < 2).mean()
    return res


rows = []
for rgrz, kgrz, rgrow in itertools.product(*GRID.values()):
    if rgrz == 0 and kgrz != GRID["Kgrz_zoo"][0]:
        continue                                   # K irrelevant without grazing
    name = f"g{rgrz}_k{kgrz}_r{rgrow}"
    nc = run(name, rgrz, kgrz, rgrow)
    row = {"run": name, "Rgrz_zoo": rgrz, "Kgrz_zoo": kgrz, "R_growth_dino": rgrow, "ok": nc is not None}
    if nc is not None:
        row.update(score(nc))
    rows.append(row)
    print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in row.items()}, flush=True)

res = pd.DataFrame(rows).round(3).sort_values("sonde_lrmse")
(SIM / "figures").mkdir(exist_ok=True)
res.to_csv(SIM / "figures/sweep_results.csv", index=False)
pd.set_option("display.width", 250)
print(res.to_string(index=False))
print("obs reference: sonde 10-51 ug/L; DO top-sensor daily range ~15 mg/L; bottom < 2 mg/L 43 % of hours")
