# Salton Sea GLM-AED: run log

Every assumption, placeholder and run result goes here. "VERIFY" = a guess that needs checking.

## Step 1: GLM binary (2026-12-09)

- **Version used: GLM 3.3.5** (official Ubuntu 24.04 build from this repo's `binaries/ubuntu/24.04/`).
  AED is selected with `wq_lib = 'api'` in this version (that's what every bundled example uses).
- Oscar is RHEL 9 (glibc 2.34); the Ubuntu 24.04 build needs glibc 2.38, so it is shipped as a
  self-contained bundle: `tools/glm-3.3.5-portable.tar.xz` (see `tools/README.md`).
- Sandbox test (Ubuntu 24.04, same binary): Sparkling, Woods, FCR and Lake Alexandrina examples
  all run unchanged to "Model Run Complete"; Lake Alexandrina writes `OXY_oxy`, `CAR_*`, `OGM_*`.
- Oscar test: `glm --help` reports Version 3.3.5 (see below).

## Step 2: met file `bcs/met_salton.csv` (2026-12-09)

Built by `scripts/make_met.py` from `data/forcing/Cleaned_CIMIS_Oasis_hourly_March1toSep3_2024.xlsx`.

Source file, as inspected:
- Station 136 Oasis (Imperial/Coachella Valley). Columns: `time` (date only), `Hour (PST)` 100..2400,
  Precip (mm), Sol Rad (W/m2), Air Temp (C), Rel Hum (%), Wind Speed (m/s), plus ETo, vapour pressure,
  dew point, wind dir, soil temp.
- "Cleaned" and raw files have identical values for the variables used (cleaning only dropped the
  station/qc columns).
- Missing: 2024-05-30 hour 2000 (1 h, interpolated) and 2024-09-03 hours 1300-2400 (12 h, dropped).
- QC flags in the raw file inside the run window: 16 air temp / RH values flagged `Y` (moderately
  outside historical range, e.g. 44.1 C on 2024-08-04) and 3 wind values flagged `I` (0.4 m/s).
  All look physically plausible, so they were **kept**.

Decisions:
| Item | Value | Source / note |
|---|---|---|
| Time stamps | interval START, PST: CIMIS hour 0100 -> 00:00, 2400 -> 23:00 | CIMIS values are hour-ending averages; GLM applies a row from its stamp forward. VERIFY against GLM docs if timing matters. |
| Record | 2024-03-01 00:00 to 2024-09-03 11:00 PST | run must stop on or before 2024-09-03 11:00 |
| `timezone` | -8 | CIMIS is PST year round |
| ShortWave | CIMIS Sol Rad, W/m2, incoming | |
| LongWave | incoming, Brutsaert clear-sky emissivity + Crawford & Duchon cloud fraction | use `lw_type = 'LW_IN'` |
| Clear-sky transmissivity | 0.75 | VERIFY; gives mean daily cloud fraction 0.18 over Mar-Sep, 17 days > 0.3 |
| Station lat/lon (for solar geometry only) | 33.53, -116.16 | VERIFY from CIMIS metadata (et.water.ca.gov is blocked from the sandbox) |
| Wind | 2 m land station, unscaled in the file | set `wind_factor = 1.3` in the nml; KEY UNCERTAINTY |
| Rain | mm/h x 24 / 1000 -> m/day | no rain at all 2024-05-18 to 2024-09-03 |
| Snow | 0 | |
| Header | `time,ShortWave,LongWave,AirTemp,RelHum,WindSpeed,Rain,Snow`, `YYYY-MM-DD hh:mm:ss` | same as the Sparkling example |

Checkpoint (2024-05-18 to 2024-09-03): no NaNs. SW 0-936 W/m2, zero at night; daily peak in the
11:00-13:00 PST hours (mean diurnal curve centred within ~15 min of solar noon, ~11:45 PST), so the
stamps aren't shifted by an hour. LW 319-523 W/m2 (the top end is slightly above the expected
~480, from hot humid monsoon nights: sigma*T^4 at 40 C is 545). Air temp 14.6-44.5 C, RH 10-81 %,
wind 0.4-6.9 m/s (mean 2.3). Plot: `bcs/met_salton_check.png`.

Smoke test: the Sparkling example's nml pointed at this met file (start 2024-05-18, stop
2024-09-03, timezone -8, subdaily) runs to completion; surface temp rises to 30-35 C and the
level drops ~5 mm/day. That only proves GLM reads the file; it is not the Salton config.

### Step 1 on Oscar (2026-12-09)
- `~/opt/glmbundle/glm --help` on Oscar prints "General Lake Model (GLM) Version 3.3.5", build 20260731. No other `glm` on PATH.
- Lake Alexandrina example on Oscar: skipped; the Salton physics run (step 4) ran on Oscar instead, which covers the same check.

## Step 3: Salton `glm3.nml`, physics only (2026-12-09)

Rebuilt from `glm-examples/LakeAlexandrina/glm3.nml` (GLM 3.3.5 names). The old config is in git history (commit 2f9081b).

### Data facts found while building it
- `miniDOT_interpolated.nc`: coordinate `depth` = 0.25, 0.75, 1.25, 2.0 is **height above bottom** (m), as Jin's notebooks say (2.0 is the warmest sensor, near the surface). 15-min data, no units/time-zone attributes (time zone VERIFY). Gap ~2024-08-05 to ~2024-08-31.
- `data/forcing/depth.nc`: `depth` = **total water depth at the mooring**, 2.50 m on 2024-05-18 falling to 2.12 m by 2024-09-01 (about 3.5 mm/day). So the mooring sits in ~2.5 m of water, near shore, not in the ~12 m deep basin. Sensors on day 1 are 0.5, 1.25, 1.75, 2.25 m below the surface.
- miniDOT O2 reaches 12-30 mg/L near the surface. At 72 g/kg and ~30 C, saturation is only ~4-5 mg/L, so these values are probably freshwater-equivalent (miniDOT assumes salinity 0) and need a salinity correction before comparing with AED (factor ~0.6). VERIFY before step 6.

### Placeholders and choices
| Item | Value | Note |
|---|---|---|
| Hypsography | original synthetic 16-level table, H -83.9 to -71.9 m | area at the surface ~1,330 km2, too large (real ~850 km2). No zero-area bottom. REPLACE |
| Surface elevation 2024-05-18 | -72.2 m -> `lake_depth = 11.7` | VERIFY against USGS Salton Sea gauge |
| `crest_elev` | -71.9 | top of table; no outflow, level only falls |
| `bsn_len` / `bsn_wid` | 50,000 / 20,000 m | VERIFY for 2024 shoreline |
| Initial temps | 26.4, 25.9, 25.6, 25.4 at 0.5, 1.25, 1.75, 2.25 m (miniDOT 2024-05-18 daily mean); 25.4 down to 11.7 m | deep values PLACEHOLDER |
| Salinity | 72 g/kg uniform | RWQCB TDS 68-86 g/L |
| `Kw` | 1.0 /m | PLACEHOLDER (Secchi ~1-1.5 m) |
| Mixing coefficients | Lake Alexandrina values | not tuned |
| `wind_factor` | 1.3 | 2 m land station; KEY UNCERTAINTY |
| `ce`, `ch`, `cd` | 0.0013 | LA values |
| Sediment | 2 zones, heights 6 and 13 m above bottom (zone 1 deep, zone 2 margins); mean 24 / 26 C, amplitude 6 / 8, peak doy 230 | context doc values |
| Inflows / outflows | none | level falls with evaporation only |
| `dt` / output | 3600 s, hourly output | |

## Step 4: first physics run (sandbox, GLM 3.3.5, 2026-12-09)
- Completes with no warnings. Runtime a few seconds.
- Surface temp: 25.7 C (May 18) -> 29.6 (Jun 7) -> 34.2 (Jul 17) -> 31.6 (Aug 26). Within 20-38 C.
  Weekly miniDOT top-sensor means over the same weeks are 25.8 -> 29.5 -> 34.1 -> 33.3 (Sep 1), so the order of magnitude is right. The real comparison is step 5a.
- Level falls smoothly 11.69 -> 11.09 m (about 5.7 mm/day, evaporation ~6 mm/day). The mooring depth falls ~3.5 mm/day, so as expected the model loses water too fast without inflows.
- **Oscar (2026-12-09):** Jin ran the same config on Oscar with the portable 3.3.5 build; it completes with the same results.

## Step 5a: temperature comparison (2026-12-09)

`python scripts/compare.py temp` -> `figures/fig_temp_compare.png`, `figures/metrics_temp.csv`.

Comparison conventions:
- miniDOT time stamps are **UTC**: the top-sensor temperature peaks at 01 UTC (17 PST) and bottoms out at 15 UTC (07 PST). Shifted -8 h to PST to match the model. `depth.nc` is assumed to use the same clock (VERIFY; it has no diurnal signal, so it hardly matters).
- Each sensor is compared at its depth below the surface: mooring water depth (depth.nc) minus its height above bottom. The model column is ~12 m deep, the mooring site ~2.5 m.
- Hourly means; obs gap 2024-08-01 to 2024-08-31 is left out of the metrics.

| Sensor (m above bottom) | ~depth below surface, day 1 (m) | hours | bias (C) | RMSE (C) |
|---|---|---|---|---|
| 2.00 | 0.50 | 1849 | -0.72 | 1.35 |
| 1.25 | 1.25 | 1849 | -0.52 | 1.28 |
| 0.75 | 1.75 | 1849 | -0.46 | 1.31 |
| 0.25 | 2.25 | 1849 | -0.51 | 1.36 |

How it looks:
- **Mean bias is cold by ~0.5-0.7 C** at every sensor; RMSE ~1.3 C. The seasonal warming (26 -> 35 C) is reproduced.
- The model misses the late-June warm step (~+2 C around 2024-06-24) and is ~1-2 C cold over 2024-07-20 to 07-31; the obs have more day-to-day (synoptic) variability than the model, which is expected for a 2.5 m deep near-shore site driven by a land station 2 m wind.
- **Diurnal stratification**: both show daily top-minus-bottom differences of 0-2 C that collapse to ~0 at night (polymictic), in phase. The obs have more frequent 3-4 C spikes in May-June that the model under-produces.
- Not tuned (no-tuning rule). Candidates: wind_factor, Kw (heat trapped near the surface), and the shallow site vs a 12 m column.
