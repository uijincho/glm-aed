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
- miniDOT O2: median 3-9 mg/L, p90 11-18, p99 19-23 (up to ~450 % sat; VERIFY spikes). Salinity correction: Dryad M1 2025 file (`reduce_M1.py` applies none itself) has DO + AOU = 4.2 / 4.7 / 5.2 mg/L (p5/50/95) = S~72 saturation -> **corrected**. The 2024 file has no AOU, so 2024 is assumed corrected by the same pipeline (VERIFY with its source). Step 6: compare as-is; `compare.py OXY_oxy 0.6` as a sensitivity only.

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

## 5b. Minimal AED (`aed/aed.nml`)
- Modules: sedflux (Constant2D), oxygen, carbon, organic_matter. From LA `aed.nml`; values from starter params doc.
- Zone order: GLM zone 1 = deep (lowest). So `Fsed_oxy = -40, -30`, `Fsed_ch4 = 5, 1` (deep, shallow); `Fsed_dic = 20, 20`.
- `bioshade_feedback = .false.` so temperature is unchanged (verified identical to physics run). Ke* values therefore inactive.
- O2 init: 402, 348, 311, 277 mmol/m3 at 0.5-2.25 m (miniDOT day 1 / 0.032); 277 below. Deep value PH.
- OM init / rates per plan (docr 2000, f_an 0.6, w_pom -0.03, etc.). N/P links set to ''; denitrification off; CH4 ebullition off.
- `ionic = 0.1` (LA value; real ~1.5), `dic_initial = 3500` VERIFY.

Run (sandbox): completes, no NaNs, O2 0-363 mmol/m3.
- **pH at t0 = 7.04-7.07, not 8.2** (checkpoint fails). Likely alk_mode/ionic/DIC combination. Not fixed (no tuning); carbon doesn't feed back on O2 here.
- `OXY_sat` is % saturation (215 % at t0, matching obs supersaturation).
- Salinity rises 72 -> 76.5 g/kg with evaporation (no inflows).
- Deep column (below the mooring depths) goes anoxic within a week.

## 6. DO (`scripts/compare.py OXY_oxy`; obs as-is)

| m above bottom | depth day 1 (m) | bias (mg/L) | RMSE (mg/L) | obs mean | model mean |
|---|---|---|---|---|---|
| 2.00 | 0.50 | -5.63 | 7.97 | 9.87 | 4.24 |
| 1.25 | 1.25 | -2.88 | 5.77 | 7.02 | 4.15 |
| 0.75 | 1.75 | -1.06 | 5.09 | 5.18 | 4.12 |
| 0.25 | 2.25 | -0.35 | 4.94 | 4.44 | 4.09 |

- Hours with DO < 2 mg/L: bottom sensor obs 43 %, model 1 %; top sensor obs 8 %, model 0 %.
- Model DO is flat (~4 mg/L, near-saturated, no vertical gradient) and decays slowly to ~2.5 mg/L. Obs swing 0 -> 20+ mg/L daily, with top-minus-bottom up to 20 mg/L.
- Main cause: no primary production in the model (no phytoplankton), so no daytime supersaturation; and the model's 2.5 m surface layer is too well mixed / not SOD-limited to give nightly near-bottom hypoxia at a 2.5 m site.

## How far off are we?
- Temperature: close. Cold ~0.5-0.7 C, RMSE ~1.3 C, diurnal stratification in phase.
- DO: far. The observed signal is a daily production/respiration cycle the minimal AED can't make. Bottom hypoxia (43 % of hours) is missed.
- Level: falls ~5.7 mm/d vs ~3.5 mm/d observed (no inflows).
- Top suspects: (1) no phytoplankton, (2) 12 m basin column vs 2.5 m near-shore site (SOD per unit volume much smaller), (3) wind_factor / land-station wind; then bathymetry, carbonate chemistry (pH 7 vs 8.2).

## 7. Phytoplankton (`aed/aed.nml`, `aed/aed_phyto_pars.csv`)
Followed: bundled Lake Alexandrina GLM-AED example (config); Siebers et al. 2025, *Water Res. X* 28:100386, doi:10.1016/j.wroa.2025.100386 (shallow eutrophic lakes, diatom + cyano groups, GLM vs satellite chl); Hipsey et al. 2019, *GMD* 12:473, doi:10.5194/gmd-12-473-2019.

- Added modules: nitrogen, phosphorus, phytoplankton. OM now mineralises to NIT_amm / PHS_frp; denitrification on (Rdenit 0.5, Kdenit 10). PO4 adsorption off. Silica off (simSiUptake = 0 in LA pars).
- SDF zones (deep, shallow): Fsed_amm 5, 3; Fsed_nit -0.05, -0.1; Fsed_frp 0.3, 0.05 (starter params).
- Groups (LA pars file, re-ordered): diatom = LA diatom, **dino = LA 'green' renamed (PH, no dino entry in LA/FCR/Woods)**, cyano = LA cyano. All rates LA, not tuned.
- Salinity: LA pars had `salTol = 0` (salinity ignored). Set `salTol = -3` (growth suppression, flat window), S_opt 30, S_maxsp 90, S_bep 0.1 for all 3 groups -> fSal = 1 at 72-77 g/kg (checked in output). Window is a guess (PH, VERIFY).
- p_initial: diatom 27, dino 20, cyano 25 mmol C/m3 (~20 ug chl/L total via Xcc). PH.
- `bioshade_feedback` still `.false.`: phyto don't change light/temperature (physics identical).

N/P initial values (uniform with depth), `wq_init_vals` in glm3.nml:
- Source: `community_science_data_AIK - nutrients and probe.csv` (ss_h2s_chl_exploration, not in this repo). No 2024 spring samples; used June 2022 + 2023 sea-site medians (ss*, excl. inflows in1/in2).
- NH4 0.87 mg/L (n=8; bimodal: 2022 ~1.0, 2023 ~0.03) -> 62.1; NO3 0.409 (n=8) -> 29.2; PO4 0.12 (n=3, 2023) -> 3.88 mmol/m3.
- **Units VERIFY:** assumed mg N/L and mg P/L. If reported as ion (NO3-, NH3, PO4 3-), true values are /4.4, /1.2, /3.1.
- In-window check (2024-08-26/27): NO3 median 0.029 (n=5), PO4 0.14 (n=10, 0.05-0.45), no NH4.
- Effect vs starter placeholders (amm 35, nit 3.6, frp 1.5): chl unchanged to 0.1 ug/L (not nutrient limited).

Run (sandbox, portable 3.3.5): completes, no NaNs, fSal = 1.
- Surface chl 20 -> ~6 (median) -> 3 ug/L. Diatoms and cyanos fall to p0 by ~day 40; dino persists (low R_resp, slow settling).
- Diatom fN 0.8, fP 0.9 at surface: losses are settling + respiration in the dark 12 m column (Kw 1.0, no bioshade), not nutrients. Cyano also hits T_max 35 C (fT = 0) on hottest days.
- End of run vs Aug 2024 samples: model NO3 8.6 mmol/m3 (0.12 mg N/L) vs 0.029 obs; FRP 6.4 (0.20 mg P/L) vs 0.14 obs.
- pH still 7.0-7.6 (not 8.2).

Chl (`scripts/compare_chl.py`; MODIS part runs on Oscar only):
- Sonde 06-30: obs 33-51 vs model 6; 08-26/27: obs 10-50 vs model 3.4. Model ~3-15x low.

DO (`compare.py OXY_oxy`):

| m above bottom | bias (mg/L) | RMSE (mg/L) |
|---|---|---|
| 2.00 | -6.28 | 8.39 |
| 1.25 | -3.60 | 6.09 |
| 0.75 | -1.82 | 5.22 |
| 0.25 | -1.14 | 4.98 |

- A diurnal DO cycle now appears but is small: surface daily range median 0.8 mg/L vs obs top sensor ~15. Not flat, still far off.
- Top suspects: 12 m dark column vs 2.5 m site (phyto spend most time in the dark), Kw/light, LA growth/loss rates (freshwater, not tuned), dino PH group.
