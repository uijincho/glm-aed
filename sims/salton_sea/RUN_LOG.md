# Salton Sea GLM-AED: run log

Every assumption, placeholder and run result goes here. "VERIFY" = a guess that needs checking.

## Step 1: GLM binary (2026-12-09)

- **Version used: GLM 3.3.5** (official Ubuntu 24.04 build from this repo's `binaries/ubuntu/24.04/`).
  AED is selected with `wq_lib = 'api'` in this version (that's what every bundled example uses).
- Oscar is RHEL 9 (glibc 2.34); the Ubuntu 24.04 build needs glibc 2.38, so it is shipped as a
  self-contained bundle: `tools/glm-3.3.5-portable.tar.xz` (see `tools/README.md`).
- Sandbox test (Ubuntu 24.04, same binary): Sparkling, Woods, FCR and Lake Alexandrina examples
  all run unchanged to "Model Run Complete"; Lake Alexandrina writes `OXY_oxy`, `CAR_*`, `OGM_*`.
- Oscar test: _pending (paste output here)_.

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
