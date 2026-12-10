# Salton Sea GLM-AED run log

VERIFY = guess to check. PH = placeholder.

## 1. GLM
- GLM 3.3.5 (Ubuntu 24.04 build), AED via `wq_lib = 'api'`.
- Oscar: `tools/glm-3.3.5-portable.tar.xz` (bundled libs + loader; Oscar glibc too old for the plain build). Version check and Salton run OK on Oscar.

## 2. Met: `bcs/met_salton.csv` (`scripts/make_met.py`)
- Source: CIMIS Oasis #136, cleaned xlsx. Hour-ending PST.
- Gaps: 2024-05-30 20:00 (1 h, interpolated); 2024-09-03 13:00 on (dropped). Record ends 2024-09-03 11:00.
- QC-flagged values (16 T/RH `Y`, 3 wind `I`) kept: plausible.

| Item | Value | Note |
|---|---|---|
| Stamps | interval start, PST (0100 -> 00:00) | VERIFY GLM convention |
| timezone | -8 | |
| SW | CIMIS Sol Rad | |
| LW | incoming, Brutsaert + Crawford & Duchon | `lw_type = 'LW_IN'` |
| Clear-sky tau | 0.75 | PH, VERIFY |
| Station lat/lon | 33.53, -116.16 | VERIFY |
| Wind | 2 m station, `wind_factor = 1.3` | KEY UNCERTAINTY |
| Rain | mm/h x 0.024 -> m/day | none in run window |

Check: no NaNs; SW 0-936, LW 319-523, T 14.6-44.5, RH 10-81, wind 0.4-6.9; SW peak at solar noon. Plot `bcs/met_salton_check.png`.

## 3. `glm3.nml` (physics only, from LakeAlexandrina 3.3.5)

Data notes:
- miniDOT `depth` = height above bottom (0.25-2.0 m); timestamps UTC.
- `depth.nc` = water depth at mooring: 2.50 -> 2.12 m (May-Sep). Mooring is near shore, not in the basin.
- miniDOT O2: median 3-9 mg/L, p90 11-18, p99 19-23 vs saturation ~4-5 mg/L at 72 g/kg. Salinity correction UNKNOWN: Dryad doi:10.5061/dryad.s7h44j1r1 landing page gives mg/L only; `reduce_M1.py` applies no correction (just loads `dissolved_oxygen`, `AOU` and resamples); any correction was upstream. Check: `scripts/check_do_saturation.py` (DO + AOU vs saturation at S=0 / 72). Step 6 plan: compare model with obs both as-is and x salinity factor (~0.6), until confirmed.

| Item | Value | Note |
|---|---|---|
| Hypsography | original synthetic, H -83.9 to -71.9 | area ~1,330 km2 (real ~850); PH, REPLACE |
| Start surface | -72.2 m -> `lake_depth = 11.7` | VERIFY |
| crest_elev | -71.9 | no outflow |
| bsn_len / wid | 50,000 / 20,000 m | VERIFY |
| Init temps | 26.4, 25.9, 25.6, 25.4 at 0.5-2.25 m; 25.4 below | deep values PH |
| Salinity | 72 g/kg | |
| Kw | 1.0 /m | PH |
| Mixing, ce/ch/cd | LA values | |
| Sediment | 2 zones (6, 13 m above bottom); mean 24/26, amp 6/8, peak doy 230 | |
| Inflows/outflows | none | level falls too fast |

## 4. Physics run
- Completes, no warnings (sandbox + Oscar).
- Surface temp 25.7 -> 34.2 -> 31.6 C. Level 11.69 -> 11.09 m (~5.7 mm/d vs mooring ~3.5 mm/d).

## 5a. Temperature (`scripts/compare.py temp`)
- Obs shifted UTC -> PST; sensors compared at depth below surface; hourly; Aug gap excluded.

| m above bottom | depth day 1 (m) | bias (C) | RMSE (C) |
|---|---|---|---|
| 2.00 | 0.50 | -0.72 | 1.35 |
| 1.25 | 1.25 | -0.52 | 1.28 |
| 0.75 | 1.75 | -0.46 | 1.31 |
| 0.25 | 2.25 | -0.51 | 1.36 |

- Cold ~0.5-0.7 C; seasonal cycle right. Misses late-June warm step and late-July heat.
- Diurnal stratification 0-2 C, mixes at night, in phase; obs have more 3-4 C spikes.
- Suspects: wind_factor, Kw, shallow site vs 12 m column.
