# Salton Sea GLM-AED run log

Running record. VERIFY = to check. PH = placeholder. Paths: repo = `uijincho/glm-aed` branch `salton-baseline`; laptop = `C:\Users\beane\Documents\GitHub\ss_h2s_chl_exploration`; Oscar as given.

## 0. Done so far

| # | Step | Commit | Output |
|---|---|---|---|
| 1 | GLM 3.3.5 running on Oscar (portable bundle) | f44c3f3 | `tools/glm-3.3.5-portable.tar.xz` |
| 2 | Met driver from CIMIS | f44c3f3 | `bcs/met_salton.csv`, `scripts/make_met.py` |
| 3 | Physics-only `glm3.nml` | c2a9359 | runs, no warnings |
| 4 | Temperature vs miniDOT | 74b8b7e | `figures/fig_temp_compare.png`, `metrics_temp.csv` |
| 5 | DO salinity-correction check | cc29c88, 62b5032 | `scripts/check_do_saturation.py` |
| 6 | Minimal AED (O2, C, OM, sedflux) + DO vs miniDOT | ca0f6e5 | `figures/fig_OXY_oxy_compare.png` |
| 7 | MODIS chl coverage check (Oscar) | ed6d14b | `scripts/modis_chl_check.py` |
| 8 | Phytoplankton (3 groups) + N + P; chl comparison | f0d72f9 | `aed/aed_phyto_pars.csv`, `scripts/compare_chl.py`, `figures/fig_chl_compare.png` |
| 9 | MODIS product check; 2.5 m column test | 3b6d41e | `glm3_shallow.nml` |
| 10 | Zooplankton (LA zoo01) | 7669ab2 | `aed/aed_zoop_pars.nml` |
| 11 | Grazing/growth sweep | da679ad | `scripts/sweep.py` |
| 12 | M1 site matchups | 3970976 | `compare_chl.py`, `sweep.py` |
| 13 | Salinity 72 -> 74 g/kg from TDS | f04cd5b | `glm3*.nml` |
| 14 | RWQCB 2024: TDS confirms 74; N/P init from RWQCB | 0634b96 | `glm3*.nml` |
| 15 | Real hypsography (CDFW ds426) | ebd33cc | `scripts/make_hypsography.py`, `data/bathymetry/` |
| 16 | Water balance: synthetic inflow 27 m³/s, 2.4 g/kg | 4bd5343 | `scripts/make_inflow.py`, `bcs/inflow_synthetic.csv` |

## 1. Data trace

| Data | Where | File / variable | Used for |
|---|---|---|---|
| Weather | repo | `data/forcing/Cleaned_CIMIS_Oasis_hourly_March1toSep3_2024.xlsx` (CIMIS Oasis #136, hour-ending PST) | met driver |
| Water depth at mooring | repo | `data/forcing/depth.nc`: `depth` | start level check, depth conversion |
| DO, temperature | repo | `data/observations/miniDOT_interpolated.nc`: `O2`, `temp`, `depth` = m above bottom, UTC | init profiles, comparison |
| DO salinity correction | Dryad M1 2025 (`M1_dissolved_oxygen.nc`) | DO + AOU | showed DO is salinity-corrected |
| Nutrients | laptop | `community_science_data_AIK - nutrients and probe.csv`: `nitrate`, `ammonia`, `phosphate` (units not stated) | N/P initial values |
| Chl, sonde | laptop | `merged_ysi_h2s.xlsx - merged.csv`: `Chlorophyll (µg/L)` (EXO factory conversion), `depth (m)` | chl magnitude check |
| Chl, satellite | Oscar | `/oscar/data/deeps/private/mfreilic/aglopez/Datasets/AQUA_CHL_2_CROPPED/*.nc`: `chlor_a` | chl timing check |
| Hypsography | laptop | `ds426.zip` (CDFW 2007 1-ft contours, NGVD29) -> `data/bathymetry/salton_hypsography_ds426.csv` | morphometry (was synthetic, 2f9081b) |
| AED template | repo | `glm-examples/LakeAlexandrina/aed/aed.nml`, `aed_phyto_pars.csv` | all AED blocks |

## 2. Examples and sources followed

- Config template: Lake Alexandrina GLM-AED example, `glm-examples/LakeAlexandrina/` (shallow, polymictic, eutrophic, mildly saline). Starter values: `salton_sea_aed_starter_params.md` (FCR / LA / Woods comparison).
- Phyto approach: Siebers et al. 2025, *Water Res. X* 28:100386, doi:10.1016/j.wroa.2025.100386 (GLM-AED 3.1.9, shallow eutrophic lakes, diatom + cyano groups, model vs satellite chl).
- GLM: Hipsey et al. 2019, *GMD* 12:473-523, doi:10.5194/gmd-12-473-2019.
- AED salinity function: `libaed-water/src/aed_bio_utils.F90` `phyto_salinity` (AquaticEcoDynamics GitHub).
- Salton facts: Hung et al. 2024, *Sci. Rep.* 14:31247 (depth, anoxia, NH4, NO3, P); Tiffany et al. 2007 (chl 30-40 µg/L spring peaks, temperature 12-40 °C, groups); RWQCB Nov 2024 / Mar 2025 (TDS 68-86 g/L, TKN, ortho-P).
- Longwave: Crawford & Duchon 1999, *J. Appl. Meteor.* 38:474. O2 saturation check: Garcia & Gordon 1992.
- MODIS: NASA Aqua MODIS L3m DAY CHL, OCI algorithm (Hu et al. 2012).

## 3. GLM

- GLM 3.3.5 Ubuntu 24.04 build, `wq_lib = 'api'`. Oscar glibc too old, so the portable bundle is used: `~/opt/glmbundle/glm`.

## 4. Met (`scripts/make_met.py`)

| Item | Value | Source |
|---|---|---|
| Stamps | interval start, PST (0100 -> 00:00), `timezone = -8` | CIMIS convention; VERIFY GLM convention |
| SW | `Sol Rad` | CIMIS |
| LW | incoming: Brutsaert clear sky + cloud from SW, `lw_type = 'LW_IN'` | Crawford & Duchon 1999 |
| Clear-sky tau | 0.75 | PH |
| Station lat/lon | 33.53, -116.16 | VERIFY |
| Wind | 2 m station, `wind_factor = 1.3` | KEY UNCERTAINTY |
| Rain | mm/h x 0.024 -> m/day | none in window |

- Gaps: 2024-05-30 20:00 interpolated; record ends 2024-09-03 11:00. 19 QC-flagged values kept.
- Check: no NaNs; SW 0-936, LW 319-523, T 14.6-44.5, RH 10-81, wind 0.4-6.9; SW peak at solar noon.

## 5. Physics (`glm3.nml`, from LA 3.3.5 example)

| Item | Value | Source |
|---|---|---|
| Hypsography | synthetic, H -83.9 to -71.9, ~1,330 km² -> **replaced, section 20** (CDFW ds426) | original glm3.nml; PH |
| Start level | -72.2 m, `lake_depth = 11.7` -> 12.53 with ds426 (section 20) | VERIFY |
| bsn_len / wid | 50,000 / 20,000 m -> wid 17,000 (section 20) | context doc; VERIFY |
| Init temp | 26.4, 25.9, 25.6, 25.4 at 0.5-2.25 m; 25.4 below | miniDOT 2024-05-18 daily mean; deep PH |
| Salinity | 72 g/kg -> **74** (sections 16, 19) | RWQCB TDS |
| Kw | 1.0 /m | PH (Secchi ~1-1.5 m) |
| Mixing, ce/ch/cd | LA values | LA example |
| Sediment | 2 zones (6, 13 -> 18 m above bottom, section 20); mean 24/26 °C, amp 6/8, peak doy 230 | context doc |
| Inflows / outflows | none -> synthetic inflow 27 m³/s (section 21) | |

- miniDOT `depth` = height above bottom (0.25-2.0 m), UTC. Mooring sits in ~2.5 m water (`depth.nc`: 2.50 -> 2.12 m): near shore, not the basin.

Results: runs clean. Surface 25.7 -> 34.2 -> 31.6 °C. Level 11.69 -> 11.09 m (~5.7 mm/d vs ~3.5 observed).

Temperature (`compare.py temp`; obs UTC -> PST, compared at depth below surface):

| m above bottom | bias (°C) | RMSE (°C) |
|---|---|---|
| 2.00 | -0.72 | 1.35 |
| 1.25 | -0.52 | 1.28 |
| 0.75 | -0.46 | 1.31 |
| 0.25 | -0.51 | 1.36 |

Cold ~0.5-0.7 °C. Diurnal stratification 0-2 °C in phase. Misses late-June and late-July heat.

## 6. DO obs check

- miniDOT O2 median 3-9 mg/L, p99 19-23 (up to ~450 % sat; VERIFY spikes).
- Dryad M1 2025: DO + AOU = 4.2 / 4.7 / 5.2 mg/L (p5/50/95) = saturation at S~72 -> salinity-corrected. 2024 file assumed the same (VERIFY). `compare.py OXY_oxy 0.6` = sensitivity only.

## 7. AED (`aed/aed.nml`)

Modules: sedflux (Constant2D), oxygen, carbon, nitrogen, phosphorus, organic_matter, phytoplankton. Starter values unless noted. `bioshade_feedback = .false.` (temperature identical to physics run).

| Item | Value | Source |
|---|---|---|
| Zone order | GLM zone 1 = deep | checked in output |
| Fsed_oxy (deep, shallow) | -40, -30 | starter params |
| Fsed_ch4 / dic | 5, 1 / 20, 20 | starter params (sulfate suppresses CH4) |
| Fsed_amm / nit / frp | 5, 3 / -0.05, -0.1 / 0.3, 0.05 | starter params (Hung 2024 bottom NH4, internal P) |
| O2 init | 402, 348, 311, 277 mmol/m³ at 0.5-2.25 m; 277 below | miniDOT 2024-05-18 / 0.032; deep PH |
| DIC / pH / ionic | 3500 / 8.2 / 0.1 | VERIFY / RWQCB / LA value (real ~1.5) |
| OM init | doc 150, docr 2000, don 30, donr 300, poc 150, pon 20, pop 1.5 | starter params (TKN, chl) |
| OM rates | hydrol 0.01, Rdom 0.02, f_an 0.6, w_pom -0.03 | starter params |
| Nitrification / denit | Rnitrif 0.05; Rdenit 0.5, Kdenit 10 | starter params |
| PO4 adsorption | off | no suspended-solids module |
| NH4 / NO3 / PO4 init | **now 10.7 / 9.5 / 1.3 from RWQCB Apr 2024 (section 19)**. Was: 62.1 / 29.2 / 3.88 mmol/m³ (0.87 / 0.409 / 0.12 mg/L), uniform | laptop nutrients csv, June 2022-23 sea-site medians (n 8 / 8 / 3); no spring 2024 samples. Units VERIFY: assumed mg N, mg P; if ion form, /1.2, /4.4, /3.1 |
| Phyto groups | diatom = LA diatom; **dino = LA 'green' renamed (PH)**; cyano = LA cyano | LA pars; no dino in LA/FCR/Woods |
| Phyto rates | LA values, not tuned | LA pars |
| Salinity | LA `salTol = 0` (ignored) -> `-3`, S_opt 30, S_maxsp 90, S_bep 0.1 -> fSal = 1 at 72-77 | `phyto_salinity` model 3; window PH |
| Phyto init | diatom 27, dino 20, cyano 25 mmol C/m³ (~20 µg chl/L) | PH |
| Silica | off (`simSiUptake = 0`) | LA pars |

## 8. Chl observations

- Sonde: 3 dates in window (06-30 aqs; 08-26/27, 12 sites); ~10-50 µg/L near 2-2.5 m. No continuous chl record (mooring files have none). Source: laptop `merged_ysi_h2s.xlsx - merged.csv`; summary `chl_obs_inventory.md`.
- MODIS (`scripts/modis_chl_check.py`, Oscar): Aqua L3m DAY `chlor_a`, 4 km, 88 px. 104/109 days have files, **44 have any valid pixel**, 34 have 10+; none in May. Monthly median 23-30 (Jun/Jul) -> 33-48 (late Aug/Sep). Sonde matchups: same order of magnitude; aqs close (47 vs 50), south basin MODIS 2-5x higher. Source: `modis_chl_assessment.md`.
- Use: 8-day lake medians (days with 5+ px), log10, timing and direction only (Spearman). No bias/RMSE against MODIS. Sonde = order-of-magnitude check.

## 9. Results with phytoplankton (sandbox + Oscar)

- Completes, no NaNs, fSal = 1.
- Surface chl 20 -> ~6 (median) -> 3 µg/L. Sonde: 33-51 vs model 6 (06-30); 10-50 vs 3.4 (08-26/27). Model 3-15x low.
- Diatoms and cyano drop to p0 by ~day 40; dino persists (low R_resp, slow settling). Surface fN 0.8, fP 0.9: losses are dark-column respiration + settling, not nutrients. Cyano hits T_max 35 °C on hottest days.
- Oscar (8a7de25): sonde matchups identical to sandbox. **MODIS 8-day Spearman rho = -0.52 (n=10 bins)**: MODIS rises Jun -> Sep, model falls. Timing wrong in direction, not just magnitude.

MODIS vs model, 8-day bins (Oscar; MODIS = lake median chlor_a mg/m³, model = surface PHY_tchla at 13:00 µg/L):

| bin centre | MODIS | days | model |
|---|---|---|---|
| 06-23 | 27.9 | 4 | 6.6 |
| 07-01 | 25.9 | 5 | 6.3 |
| 07-09 | 21.4 | 2 | 6.3 |
| 07-17 | 34.3 | 3 | 6.2 |
| 07-25 | 22.2 | 5 | 5.8 |
| 08-02 | 22.3 | 5 | 4.5 |
| 08-10 | 32.5 | 3 | 4.1 |
| 08-18 | 24.7 | 5 | 3.9 |
| 08-26 | 39.4 | 5 | 3.5 |
| 09-03 | 60.9 | 3 | 3.3 |

- N/P init swap (starter -> data): chl change < 0.1 µg/L.
- End vs Aug 2024 samples: NO3 0.12 vs 0.029 mg N/L; PO4 0.20 vs 0.14 mg P/L.
- pH 7.0-7.6 (not 8.2).

DO (`compare.py OXY_oxy`):

| m above bottom | bias (mg/L) | RMSE (mg/L) |
|---|---|---|
| 2.00 | -6.28 | 8.39 |
| 1.25 | -3.60 | 6.09 |
| 0.75 | -1.82 | 5.22 |
| 0.25 | -1.14 | 4.98 |

- Oscar output identical. vs no-phyto run (section 6 of ca0f6e5): model mean DO fell 4.1-4.2 -> 3.3-3.6 mg/L, bias worse at every sensor. Phyto respiration and decay in the dark column consume more O2 than surface production adds.
- Surface daily DO range: model 0.8 mg/L vs obs ~15. Hours < 2 mg/L at bottom sensor: obs 43 %.

## 10. How far off were we? (after phytoplankton, before sections 12-21; current state in section 22)

- Temperature: close (cold ~0.6 °C, RMSE ~1.3).
- DO: far. Daily cycle now present but ~20x too small; bottom hypoxia missed.
- Chl: 3-15x low and declining; MODIS timing anti-correlated (rho -0.52).
- Level: falls ~5.7 vs ~3.5 mm/d (no inflows).
- Top suspects: (1) 12 m dark basin column vs 2.5 m near-shore site; (2) Kw / light; (3) LA freshwater phyto rates, dino PH; (4) wind_factor; then bathymetry, carbonate chemistry.

## 11. MODIS product check (Jin asked: not deseasonalized?)

- `compare_chl.py` reads the NASA files directly: Oscar `.../aglopez/Datasets/AQUA_CHL_2_CROPPED/AQUA_MODIS.<date>.L3m.DAY.CHL.x_chlor_a_clipped.nc`, `chlor_a` in mg/m³.
- In `uijincho/salton_sea_cnn` (README, `dataprep.ipynb`), that folder is a read-only input (`CHL_DIR`). Only SST is deseasonalized (monthly climatology removed). CHL is kept raw; `MODIS_stacked/` CHL is gap-filled, `MODIS_stacked_raw/` is not. Neither stack is used here.
- The values are absolute (21-61 mg/m³), not anomalies. **Not deseasonalized.**

## 12. 2.5 m column test (`glm3_shallow.nml`, out `output_shallow/`)

Why: the main suspect is the 12 m dark column vs the 2.5 m mooring site (sections 9-10). Structural change only: no rates changed.

| Item | Baseline | Test | Source |
|---|---|---|---|
| H | -83.9 .. -71.9 (16 levels) | -74.7, -73.5, -72.7, -71.9 | top of synthetic table |
| A | synthetic | same table, interpolated at -74.7 | PH |
| lake_depth | 11.7 | 2.5 | `depth.nc` 2024-05-18 = 2.50 m |
| zone_heights | 6, 13 | 1.25, 3.5 (zone 1 = bottom gets ~all flux, deep-zone rates) | PH |
| Init depths | ..., 11.7 | ..., 2.5 | |

Results (sandbox; `GLM_OUT=output_shallow` for the compare scripts):
- Temperature: bias -0.45 to -0.85 °C, RMSE 1.4-1.8 (baseline 1.3).
- Chl: surface 20 -> 39.6 (06-30) -> ~300 (08-26/27) -> 430 at the end. Direction now matches MODIS (rising), magnitude overshoots ~10x by late Aug. Dino drives it (to ~1,440 mmol C/m³); diatoms still crash.
- DO bias -3.4 to -7.2 mg/L (worse than baseline). Surface daily range 1.6 mg/L (baseline 0.8, obs ~15). Bottom sensor < 2 mg/L: model 88 % of hours, obs 43 % (baseline 1 %). SOD of -40 mmol/m²/d over 2.5 m removes O2 ~5x faster per volume.
- pH 7.1 -> 8.5 (CO2 drawdown by the bloom).
- Artifact: salinity 72 -> 96 g/kg, because the same ~0.6 m evaporation (no inflows) removes ~25 % of a 2.5 m column. Level 2.5 -> 1.86 m (mooring 2.50 -> 2.12).
- Oscar (64e8df9): identical sonde matchups. **MODIS 8-day Spearman rho = +0.47 (n=10)** (baseline -0.52).

| bin centre | MODIS | days | model |
|---|---|---|---|
| 06-23 | 27.9 | 4 | 34.7 |
| 07-01 | 25.9 | 5 | 40.3 |
| 07-09 | 21.4 | 2 | 51.7 |
| 07-17 | 34.3 | 3 | 64.1 |
| 07-25 | 22.2 | 5 | 84.3 |
| 08-02 | 22.3 | 5 | 113.2 |
| 08-10 | 32.5 | 3 | 147.2 |
| 08-18 | 24.7 | 5 | 222.2 |
| 08-26 | 39.4 | 5 | 297.5 |
| 09-03 | 60.9 | 3 | 402.8 |

- Early bins match in magnitude (35-40 vs 26-28). MODIS is flat through Jul then rises late Aug; model rises steadily and exponentially (~12x). Positive rho comes from both ending high, not from matching shape.
- Read: the dark deep column was the main reason chl fell. In the shallow column, light is no longer limiting, so the untuned LA 'green'-as-dino group grows without a loss term (no grazing, no zooplankton). DO is still SOD-dominated, with too little daytime production at the sensors.

## 13. Zooplankton (`aed_zooplankton`, `aed/aed_zoop_pars.nml`)

Why: the shallow run had no loss term on dino (section 12). Source: LA example `aed.nml` (`&aed_zooplankton`, commented out there) + `aed_zoop_pars.nml`, unchanged except:

| Item | LA | Salton | Reason |
|---|---|---|---|
| Group | zoo01 (1 group) | zoo01 | LA `the_zoops = 1` |
| Prey | PHY_green 0.5, PHY_diatom 0.3, OGM_poc 0.2 | PHY_dino (was green), diatom, poc | our dino = LA green |
| Smax_zoo | 35 | 90 | `fSalinity_Limitation` (libaed-water `aed_zoop_utils.F90`) multiplies respiration by ~11 at 72 g/kg with Smax 35. Salton zooplankton are halotolerant (PH) |
| Other | Rgrz 1.1, Kgrz 41.7, theta_grz 1.08, Rresp 0.08, zoop_initial 2.9 | same | LA |

- Runs clean (sandbox) both configs. New warning: `theta_growth for group 1 < 1.01` (LA zoo01 `theta_resp_zoo = 1`).
- **Result: boom-bust.** Zoo 3 -> ~105 mmol C/m³ by week 2, eats dino and diatoms to ~0 within 2 weeks, then starves (back to min by ~week 8). Cyano (not prey) is the last group and fades by Aug.
- Surface chl, 12 m / 2.5 m: 20 -> 0.2 / 4.6 (06-30) -> ~0 / 0.1 (08-26). Sonde 10-50. MODIS check not run (chl ~0).
- DO bias: 12 m -0.98 to -6.17, 2.5 m -3.69 to -7.61 mg/L (~same as without zoo).
- Read: LA zoo01 grazing at Salton temperatures (theta 1.08 at ~32 °C -> ~2.8/d) is far stronger than dino/diatom growth. Untuned freshwater grazer + untuned phyto = unstable predator-prey. Further progress needs calibration (grazing, phyto growth/loss), which the no-tuning rule excludes.

## 14. Grazing/growth sweep (`scripts/sweep.py`; Jin chose this over the no-tuning rule)

Config: `glm3_shallow.nml` (2.5 m) + zoo. 25 runs, results `figures/sweep_results.csv` (not tracked; copy in project files). Sandbox, no MODIS.

| Swept | Values | LA value |
|---|---|---|
| zoo01 Rgrz_zoo (/d) | 0, 0.1, 0.25, 0.5, 1.1 | 1.1 |
| zoo01 Kgrz_zoo (mmol C/m³) | 41.7, 150 | 41.7 |
| dino R_growth (/d) | 0.7, 1.4, 2.1 | 0.7 |

Scores: sonde log10 RMSE (11 values); DO RMSE (4 sensors); top-sensor daily DO range (obs ~15); bottom < 2 mg/L (obs 43 %); MODIS rho on Oscar.

| Run | sonde lRMSE | chl 06-30 / 08-26 | chl max | DO RMSE | DO range | hyp % |
|---|---|---|---|---|---|---|
| **Rgrz 0.25, K 41.7, Rg 0.7** | **0.26** | 31 / 13 | 45 | 7.1 | 1.2 | 94 |
| Rgrz 0.25, K 150, Rg 0.7 | 0.99 | 37 / 276 | 395 | 6.9 | 1.4 | 89 |
| no grazing, Rg 0.7 | 1.02 | 40 / 302 | 432 | 6.9 | 1.5 | 88 |
| Rgrz 1.1 (LA), any | 1.6-1.9 | 4.5 / 0.1-0.4 | 21-29 | 7.1-7.2 | 1.1 | 93-94 |
| Rg 1.4-2.1, weak grazing | 1.2-1.7 | 400-1080 / 265-1390 | ~1,100-1,400 | 6.0-6.2 | 3.9-4.4 | 50-57 |

- Best sonde fit: Rgrz 0.25, other values LA. Chl 21 -> peak ~43 (late Jul / early Aug) -> 13 by end. Dino dominates; diatoms gone by ~day 50, cyano fades through Jul.
- Knife-edge: Rgrz 0.1 = runaway, 0.5 = collapse. Not a robust calibration.
- DO is not fixed by any run. The largest daily range (4.4 mg/L, still ~1/3 obs) and the closest hypoxia (50 %) only come with unrealistic chl (> 1,000). DO is limited by something other than phyto biomass: suspects SOD -40 over 2.5 m, salinity artifact (96 g/kg), light (Kw 1.0, no bioshade), and a 1-D column vs a near-shore site.
- Oscar (3020f9c): same scores as sandbox, plus MODIS rho. Best sonde run **rho -0.65**. Every run with rho > 0 (+0.46 to +0.47) is weak/no grazing and runs away to 400-1,400. Runs that collapse: -0.04 to -0.46.

| Run | sonde lRMSE | MODIS rho |
|---|---|---|
| Rgrz 0.25, K 41.7, Rg 0.7 | 0.26 | -0.65 |
| Rgrz 0.25, K 150, Rg 0.7 | 0.99 | +0.47 |
| no grazing, Rg 0.7 | 1.02 | +0.47 |
| Rgrz 0.25, K 150, Rg 2.1 | 1.19 | -0.61 |
| Rgrz 1.1 (LA), Rg 0.7 | 1.90 | -0.46 |

- Read: no run fits both magnitude (sonde) and timing (MODIS). MODIS is flat through Jul and rises late Aug; the model either grows steadily (runaway, right direction) or blooms and is grazed down (right size, wrong timing). The late-Aug rise isn't reproduced by any grazing/growth pair. Positive rho here only means "ends high".
- Sweep run on a column whose salinity climbs 72 -> 96 g/kg and concentrates everything ~25 % (no inflow). Fix that before reading more into rates.

## 15. Sites (site map from Jin, 2026-12-10; coordinates read off the map, VERIFY)

| Site | Lat, Lon | Setting |
|---|---|---|
| M1 | 33.408, -116.033 | west/NW shore, on the 2.5 m shallow-margin contour. **= our mooring** (2.5 m water, matches Dryad M1 files) |
| M2 | 33.426, -115.945 | offshore, deeper north basin |
| MET | 33.479, -116.052 | north shore |
| JPL | 33.228, -115.830 | SW, platform |

- Matchups now use M1 (`compare_chl.py`, `sweep.py`): sonde score also on north-shore sites near M1 (aqs, ss1-3, ~7-8 km N); south-basin nasa sites (~25 km) reported separately. MODIS: M1 window = pixels within +-0.06 deg (~3x3 at 4 km, >= 2 valid px/day) alongside the lake median. Lake-wide scores kept.
- M1 window not yet run on Oscar. Near-shore pixels may be flagged often (adjacency), so expect fewer bins.
- Lead: the map shows real bathymetry contours (-68 to -84 m). Its source paper/dataset may hold a hypsography to replace the synthetic table. Find the citation.
- Water balance (synthetic inflow to track `depth.nc`): on hold until Jin says go.

## 16. Initial salinity from TDS

- Source: Supp. Fig. 3 of the paper Jin shared (Appendix A: USBR quarterly TDS 2004-2020, https://www.usbr.gov/lc/region/programs/saltonsea.html; RWQCB quarterly 2023-present, https://www.waterboards.ca.gov/coloradoriver/water_issues/programs/salton_sea/salton-sea-water-quality.html; UCLA gravimetric, June 2026). Axis says mg/L, values are g/L. Conductivity-to-salinity conversions don't apply to Salton brine (paper).
- Values read off the figure (VERIFY): RWQCB late 2023 / Jan 2024 73-82 (median ~77); Apr-Jul 2024 75-81 (median ~78); late 2024 68-86; 2025 65-83. UCLA 2026: 82-86. USBR rise ~2016-2020: ~58 -> 75 (~4 g/L/yr).
- RWQCB PDFs (`Apr2024_SS_data.pdf`, `Jul2024_SS_data.pdf`) not read: waterboards.ca.gov is blocked from the sandbox. No station names yet, so no M1-nearest value.
- `the_sals` 72 -> **74 g/kg** (both configs): 78 g/L / brine density ~1.055 (VERIFY). Uncertainty: 2024 scatter 65-86 g/L (~62-81 g/kg).
- Effect: temperature unchanged to <0.01 °C RMSE; chl scores unchanged.
- Water-balance target (fix still on hold): TDS roughly flat Jan -> Jul 2024 within scatter (~77 -> 78 g/L), so modelled salinity should stay ~74-75 g/kg over the run, not climb to 77 (12 m) or 96 (2.5 m).

## 17. Supplement mined (Arzeno-Soltero et al., J. Hydrol., S0022169426018238, mmc1.pdf, 6 pp.)

| Item | Found | Where | Used? |
|---|---|---|---|
| TDS values | Figure only, no table (USBR 2004-2020, RWQCB 2023-, UCLA June 2026 gravimetric, 10 samples x 3) | Supp. Fig. 3, p. 4 | already read off (section 16) |
| Density vs conductance | UCLA lab: 1054-1059 kg/m³ at 63-94 mS/cm (8 samples). USBR major ions + Boehrer et al. 2010 method: 1030-1052 at 53-80 mS/cm, polynomial fit (coefficients in main paper Appendix B, not in supplement) | Supp. Fig. 4, p. 5 | yes: confirms ~1.055 for g/L -> g/kg (74 g/kg kept) |
| Morphometry 2026 | ~750 km², ~4.6 km³ (mean depth ~6 m), max depth ~11 m (Pacific Institute) | Supp. Figs. 1-2, pp. 2-3 (read off log axes, VERIFY) | check only: synthetic table area (~1,330 km²) ~1.8x too large |
| Morphometry 2002 | ~950 km², ~9.3 km³, max ~15 m (Salton Sea Authority) | same | no |
| M1/M2/MET/JPL coordinates, depths | not in supplement | main paper (Fig. 1 = Jin's site map) | no |
| Hypsography / bathymetry | not in supplement; map contours come from the main paper | main paper | lead |

- Config changed: nothing. Leads in the main paper: Appendix B polynomial, site table (coordinates, depths), bathymetry source behind Fig. 1.

## 18. Main paper mined: Arzeno-Soltero et al. 2026, *J. Hydrol.* 681:136726, doi:10.1016/j.jhydrol.2026.136726 (data: Dryad doi:10.5061/dryad.s7h44j1r1)

| Item | Found | Page | Effect |
|---|---|---|---|
| Deployment | M1, M2 moorings **15 Mar - 13 Dec 2025** | p. 2, sec. 2.2.1 | Our miniDOT file is 2024 (2024-05-18 -> 2025-01-03): a different deployment from the paper's. **Same site as M1: per Jin (2026-12-10), believed same site.** |
| Mooring depths | M1 ~2.5 m, M2 ~11 m nominal; M1 sensors 0.5-1.0 m apart, M2 1-2 m | p. 2 | consistent with `glm3_shallow.nml` (2.5 m) |
| Coordinates | not given in text, map only (Fig. 1) | p. 2 | keep map read-off (section 15, VERIFY) |
| DO processing | factory salinity correction removed, Garcia & Gordon 1992 at 85 ppt; vs 10 Winkler samples DO is +1.2 mg/L high (sd 0.54): upper bound | p. 2 | obs DO may be ~1.2 mg/L high (if our 2024 file was processed the same way, VERIFY) |
| Bathymetry | CDFW 2007, "Bathymetric contours (1 foot) - Salton Sea [ds426]", BIOS; from CH2M TIN `xysalt02_tin`; NGVD29; File Geodatabase, EPSG:3310. Download `https://filelib.wildlife.ca.gov/Public/BDB/GIS/BIOS/Public_Datasets/400_499/ds426.zip` (metadata DS0426.html) | p. 2 Fig. 1; refs p. 10 | **hypsography source.** Host blocked from sandbox: needs download by Jin |
| Density (App. B) | rho(T,C) = rho_fw(T) + 43.679 - 0.728 C + 0.011 C² - 0.002 T C (C = specific conductance, mS/cm; rho_fw eq. B.2) fit to USBR major ions + Boehrer et al. 2010 | p. 9 | not used: GLM takes salinity, not conductance. At C 78, T 30: ~1045 kg/m³; UCLA lab 1054-1059 (Supp. Fig. 4) |
| Salinity | ~85 g/L TDS June 2026; no conductivity-to-salinity conversion applies to Salton brine | p. 2, App. A | keeps 74 g/kg for 2024 (section 16) |
| Morphometry | area ~650 km², max depth ~11 m, fetch ~52 km, level falling ~0.2 m/yr | pp. 2, 8 | bsn_len 50,000 consistent; synthetic area (~1,330 km²) ~2x too large |

- Config changed: nothing.

## 19. RWQCB 2024 station data (`Apr2024_SS_data.pdf`, `Jul2024_SS_data.pdf`, from Jin; source page in section 16)

All stations are south basin (none near M1).

| Date | Station | Lat, Lon | TDS (mg/L) | SpC (µS/cm) | ortho-P (mg P/L) | NO3 (mg N/L) | NH4 (mg N/L) | TKN | TP |
|---|---|---|---|---|---|---|---|---|---|
| 2024-04-23 | USGS02 | 33.233, -115.750 | 78,000 | 88,621 | 0.073 | 0.066 | 0.1 | 7.2 | 0.17 |
| 2024-04-23 | USGS03 | 33.233, -115.633 | 54,000 | 86,519 | 0.018 | 1.4 | 0.5 | 5.7 | 0.31 |
| 2024-04-23 | USGS05 | 33.149, -115.728 | 78,000 | 87,978 | ND | 0.2 | 0.2 | 5.4 | 0.16 |
| 2024-07-16 | USGS03 | 33.233, -115.633 | 75,000 | 90,384 | 0.018 | 0.16 | 0.5 | 5.4 | 0.18 |
| 2024-07-16 | USGS05 | 33.149, -115.728 | 81,000 | 87,543 | 0.017 | ND | 0.7 | 6.2 | 0.19 |

Pages: site table p. 1, nutrients p. 3 ("-2-"), TDS p. 3 ("-3-") in both files. ND: ortho-P < 0.016, NO3 < 0.0038.

- TDS: 78 g/L mean of 4 samples (USGS03 Apr 54 g/L excluded: SpC is normal at 86.5 mS/cm, so the TDS looks like a lab outlier; also NO3 1.4, inflow-influenced?). Matches the figure read-off. Density via App. B at SpC 88 mS/cm, 25 °C: ~1,057 kg/m³ -> **74 g/kg kept** (now from data, not the figure).
- No drift Apr -> Jul (78 -> 78 g/L): water-balance target unchanged (~74 g/kg flat).
- **N/P initial values replaced** with RWQCB 2024-04-23 USGS02 + USGS05 (lab methods, units explicit, closest date): NH4 0.15 mg N/L = 10.7, NO3 0.133 = 9.5, ortho-P 0.04 (ND as half DL) = 1.3 mmol/m³. Was community-science June medians (62.1 / 29.2 / 3.88).
- Unit check on the community csv: its NO3 (0.41) and PO4 (0.12) are ~3x RWQCB, close to the 4.4x / 3.1x ion-vs-element factors. Suggests the community values are mg NO3/L and mg PO4/L (VERIFY), so the earlier conversion overstated them.
- Effect (sandbox sweep rerun, 2.5 m): best run unchanged (Rgrz 0.25, K 41.7, Rg 0.7); sonde lRMSE 0.26 -> 0.23, M1 sites 0.25; chl 06-30 / 08-26 = 31 / 15. Others within a few %. Not nutrient-limited.

## 20. Real hypsography (CDFW ds426)

- Source: CDFW 2007, "Bathymetric Contours (1 foot) - Salton Sea [ds426]", BIOS (CH2M TIN `xysalt02_tin`), NGVD29 ft, NAD83 Teale Albers. Cited in Arzeno-Soltero et al. 2026 Fig. 1. File: laptop `ss_h2s_chl_exploration/ds426.zip` (shapefile, 735 polylines, -278 to -221 ft).
- Method: `scripts/make_hypsography.py <ds426.shp>`: area per 1-ft contour = union of its closed rings (shapely polygonize). Islands counted as water. Output `data/bathymetry/salton_hypsography_ds426.csv` (58 levels, area monotonic).
- Check: at -72.2 m: 859 km², 6.7 km³, mean depth 7.8 m, max depth 12.5 m. Context doc estimate 800-900 km² (2024); paper 650 km², max ~11 m (2025-26, lower level). Synthetic table had ~1,330 km² at the same level.

| Item | Before | Now |
|---|---|---|
| H / A (`glm3.nml`) | synthetic, 16 levels, -83.9 to -71.9 | ds426, 58 levels, -84.734 to -67.361 m |
| crest_elev | -71.9 | -67.361 (top contour; no outflow) |
| lake_depth | 11.7 | 12.53 (surface -72.2 m VERIFY; datum of -72.2 vs NGVD29 VERIFY) |
| bsn_wid | 20,000 | 17,000 (859 km² / 50 km; VERIFY) |
| zone_heights | 6, 13 | 6, 18 (top must reach crest depth 17.4 m; GLM warning) |
| `glm3_shallow.nml` slab | synthetic areas | ds426 levels -245 to -236 ft (743-869 km²) |

Results (sandbox):
- 12 m: temperature RMSE 1.26-1.34 °C (was 1.29-1.37), bias -0.39 to -0.66. DO bias -0.96 to -6.16 (~unchanged). Level 12.53 -> 11.87 m (-0.66 m, ~6 mm/d; mooring -0.38 m). Salinity 74 -> 80.4.
- 2.5 m: temperature RMSE 1.32-1.62. Salinity 74 -> 100 (water balance).
- Sweep rerun (2.5 m): best still Rgrz 0.25, K 41.7, Rg 0.7; sonde lRMSE 0.23 -> 0.39 (chl 06-30 / 08-26 = 31 / 8); DO range 0.9 mg/L, bottom hypoxia 76 % (obs 43 %). Others similar.

## 21. Water balance: synthetic inflow (`scripts/make_inflow.py` -> `bcs/inflow_synthetic.csv`)

Targets: level falls like `depth.nc` (2.495 -> 2.123 m, -0.373 m, 2024-05-18..09-03); salinity ~flat near 74 g/kg (RWQCB Apr -> Jul 2024: 78 -> 78 g/L mean; USGS05 78 -> 81, +4 %).

| Item | Value | Source |
|---|---|---|
| Flow | constant **27 m³/s** | sized to the level target (25 -> -0.395 m, 30 -> -0.343 m, 27 -> -0.374 m). Gauged rivers 2012-16: New 560 + Alamo 800 + Whitewater 55 cfs = 40 m³/s (DWR SSMP Water Demand and Supply Study tech memo, 2017, Table 6); paper: inflows -22 % 2004-2024 (Arzeno-Soltero 2026 p. 2). 27 m³/s is plausible |
| FLOW units | m³/s | checked: 25 x 86400 (m³/d) flooded the lake to the crest |
| Salinity | **2.4 g/kg** (river-like) | flow-weighted: New 3.0, Alamo 2.1, Whitewater 0.9 ppt (same memo, Table 2). Sources: RWQCB watershed page https://www.waterboards.ca.gov/rwqcb7/water_issues/programs/salton_sea/watershed.html |
| Temperature | daily mean air temperature (`met_salton.csv`) | PH |
| OXY / N / P | 220 / lake initial (10.7, 9.5, 1.3) mmol/m³ | PH: neutral; river nutrient loads not modelled (lead) |
| Geometry | strm_hf_angle 65, strmbd_drag 0.016 (LA); strmbd_slope 0.5 (PH) | LA example |

Inflow salinity choice (12 m run, Q 27):

| SALT_in | level change | salinity end | |
|---|---|---|---|
| none (no inflow) | -0.66 m | 80.4 | |
| 74 (lake-like) | -0.37 m | 80.2 | adds salt |
| **2.4 (river-like)** | **-0.37 m** | **77.0** | **chosen: closest to flat; +4 % matches USGS05 Apr -> Jul** |

A falling level with no outflow must raise salinity (~4-5 % for -0.37 m on a 7.8 m mean depth). Exact flat is not reachable without a salt sink; river-like is the realistic, closest option.

Results (sandbox):
- 12 m: level -0.374 m (target -0.373). Salinity 74 -> 77.0. **Temperature improved**: bias -0.09 to -0.39 °C, RMSE 1.20-1.28 (was 1.26-1.34). DO bias -0.53 to -5.79 mg/L (slightly better).
- 2.5 m: level -0.365 m; salinity 74 -> 86.6 (was 100). Remaining rise is a slab artifact: the same evaporation over a 2.5 m column with no exchange with the main lake.
- Sweep rerun (2.5 m): best still Rgrz 0.25, K 41.7, Rg 0.7: sonde lRMSE 0.36 (M1 sites 0.36), chl 06-30 / 08-26 = 28 / 9; DO range 0.8 mg/L, bottom hypoxia 78 %. No-grazing runs now peak ~275 (was ~430).
- Oscar sweep (19d3ade), MODIS rho lake / M1 window:

| Run | sonde lRMSE | chl 06-30 / 08-26 | lake rho | M1 rho |
|---|---|---|---|---|
| Rgrz 0.25, K 41.7, Rg 0.7 (best sonde) | 0.36 | 28 / 9 | -0.56 | -0.18 |
| weak/no grazing, Rg 0.7 | 0.87-0.90 | 34-37 / 200-219 | +0.47 | -0.06 |
| Rgrz 0.5-1.1, Rg 2.1 (collapse) | 1.47-1.76 | 2-4 / 0.2-0.5 | +0.08 | +0.75 |
| Rgrz 0.25, K 150, Rg 1.4 | 1.06 | 336 / 257 | -0.56 | -0.67 |

- Read: still no run fits both. The best sonde fit blooms in July and declines; MODIS rises late Aug. The +0.75 M1 rho comes from runs whose chl is ~0 (ranks of noise-level values), so it is not meaningful. Grazing x growth can't produce a late-summer rise: the sweep has done what it can.
- Water balance did not change the picture (lake rho -0.65 -> -0.56 for the best run).

## 22. Current state (pause point, 2026-12-10)

Configs (both: GLM 3.3.5, AED with sedflux, oxygen, carbon, N, P, OM, 3 phyto, 1 zoo; real hypsography; salinity 74 g/kg; synthetic inflow 27 m³/s at 2.4 g/kg; N/P init from RWQCB Apr 2024):
- `glm3.nml`: full 12.5 m basin column.
- `glm3_shallow.nml`: 2.5 m column at the M1 mooring depth.
- Committed zoo grazing = LA (Rgrz 1.1). The best sweep value (0.25) is set only by `sweep.py`, not in the pars file.

How far off (sandbox, 12 m / 2.5 m):

| Variable | 12 m | 2.5 m | Obs |
|---|---|---|---|
| Temperature bias / RMSE | -0.09 to -0.39 / 1.20-1.28 °C | -0.02 to -0.74 / 1.27-1.73 | miniDOT |
| DO bias (4 sensors) | -0.5 to -5.8 mg/L | -2.0 to -6.4 | miniDOT |
| Level change | -0.374 m | -0.365 | -0.373 (`depth.nc`) |
| Salinity end | 77.0 | 86.6 (slab artifact) | ~flat 78 g/L (~74 g/kg) |
| Chl, committed (LA grazing) | ~0 after June | ~0 after June | sonde 10-51; MODIS 21-61 |
| Chl, best sweep (Rgrz 0.25) | | 28 (06-30) / 9 (08-26); lake rho -0.56, M1 rho -0.18 | |
| DO daily range, top sensor | <1 | 0.8 (best sweep) | ~15 mg/L |

Main gaps: (1) chl timing: no run reproduces MODIS's late-Aug rise; (2) DO daily swing ~20x too small in every run; (3) bottom hypoxia over-predicted in 2.5 m runs (76-94 % vs 43 %).

Paused (proposed, not started): river nutrient loads in the inflow (New/Alamo, RWQCB/USGS data); then DO (SOD, light, bioshade).

## 22b. Figures regenerated (2026-12-10)
- `aed_zoop_pars.nml`: zoo01 `Rgrz_zoo` 1.1 -> 0.25 /d (best sonde score, sec. 14/21 sweep). Applies to both columns.
- `compare.py`, `compare_chl.py`: short titles ("Temperature: model vs miniDOT (12 m column)"), units on axes, one legend; bias/RMSE moved to panel right.
- Sandbox results, grazing 0.25: 12 m temp bias -0.09 to -0.39, RMSE 1.20-1.28; DO bias -0.65 to -5.88. 2.5 m temp RMSE 1.27-1.73; DO bias -1.8 to -6.2.
- Surface chl: 12 m column declines 20 -> 1.3 ug/L (sweep was tuned on 2.5 m column only); 2.5 m column 20 -> 38 (mid-Jul) -> 9.5.
- Chl figs here lack MODIS (data on Oscar only).

## 22c. Diurnal DO phase check (2026-12-10)
- `scripts/diurnal.py` (after `compare.py OXY_oxy` for both columns; `compare.py` now writes `series_<tag>.csv`). Hour-of-day composite (PST), lag = best cross-correlation of 24 h-detrended hourly series (-12..12 h).
- Obs: max 16-17 h, min 06-10 h, amplitude 4.7-11.1 mg/L.
- Model top sensor (2.0 m hab): max 16-17 h, min 06 h, lag 0 h, r 0.64 (12 m) / 0.69 (2.5 m). Amplitude 0.29 / 0.57 mg/L (~20-40x too small).
- Model 1.25 m: lag 2 h. Lower sensors (0.75, 0.25 m): out of phase (max at 01 h or 07 h; lag 3-12 h). Guess: night convective mixing carries surface water down in the model; not checked.
- Output: figures/diurnal_OXY_oxy.csv, fig_OXY_oxy_diurnal.png.

## 22d. DO equations and parameters (2026-12-10)
- `do_equations_params.md`: every DO term, its equation from libaed-water 2.3.8 source (commit 86b892e~1) and the values set. Findings: SOD scales by min(3, fDO·fT); diatom/dino fT = 1; zoo respiration has no direct O2 term; Schmidt salinity clipped at 75.

## 23. Repo notes
- Figures and metrics in `figures/` are generated, not tracked (5862798). Copies of key figures are kept in project files.
- Model output (`output*/`) and sweep runs (`sweep/`) are gitignored.
- Commit-by-commit list: project file `salton-baseline/CHANGELOG.md`.

## 24. Open VERIFY items

obs DO processing (Winkler +1.2 mg/L); M1/M2 coordinates; g/L -> g/kg density; community-csv nutrient units (ion form?); GLM met time-stamp convention; station lat/lon; start level (and its datum vs NGVD29); basin width; inflow temperature, DO and nutrient loads; 2024 DO correction; DIC/alkalinity; salinity windows for phyto and zoo groups.

## 25. Deferred / data leads (2026-12-10)
1. **DO spike QC (deferred).** miniDOT top-sensor peaks of 19-23 mg/L (~450% saturation) are taken as real for now. Later: check peak shape (single-hour spikes vs smooth diel rise) and whether adjacent sensors show the same peaks at the same time.
2. **Plankton data lead (request pending).** Jin's mentor has plankton data: taxa/population counts and concentrations. Use: replace the LA green "dino" group with Salton taxa, set group biomass, and constrain chl:C (Xcc). Useful format: one row per sample (date, time, site/lat-lon, depth, taxon, count in cells/L or biovolume, method), plus chl-a and any C, N or P from the same samples.
