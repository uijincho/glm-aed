# DO terms: equations and parameters as set

Source code: libaed-water 2.3.8 (the version in the Oscar/sandbox GLM bundle), GitHub AquaticEcoDynamics/libaed-water, commit `86b892e~1` (the last commit before 3.0.0). Files are cited as `file:line` at that commit.
Configs: `sims/salton_sea/aed/aed.nml`, `aed_phyto_pars.csv`, `aed_zoop_pars.nml`, `glm3.nml`. The 2.5 m column (`glm3_shallow.nml`) uses the same values except for geometry. Units: O2 and C in mmol/m³ (O2 mg/L = ×0.032), rates in /d, T in °C.

dO2/dt = air-water + sediment + phyto (GPP − resp) − DOC mineralisation − nitrification − CH4 oxidation + inflow + mixing

## 1. Air-water exchange (surface layer)
`aed_oxygen.F90:310-340`, `aed_util.F90:375-535, 540-567`

| equation | parameter | value | units | source |
|---|---|---|---|---|
| F = k·(f_pres·O_sat(S,T) − O2) | oxy_piston_model | 1 (default) | - | not set in nml, so the code default applies |
| k = 0.31·U10²·(Sc/660)^−x, with x = 0.5 (0.66 if U10 < 3) | (Wanninkhof 1992) | | cm/h → m/s | code |
| Sc = (0.9 + S/350)·(2073.1 − 125.62T + 3.6276T² − 0.043219T³) | schmidt_model | 2 (hard-coded) | - | code; **S clipped to 75, T to 38** |
| O_sat = Riley & Skirrow (1974) fit in S, T | - | - | mmol/m³ | code; fit extrapolated at S 74-87 |
| f_pres = 1 when altitude ≤ 1 m | altitude | 0 (default) | m | not set (lake is about −72 m) |
| U10 = met wind × wind_factor (height correction = 1 at windHt = 10) | wind_factor | 1.3 | - | glm3.nml; placeholder |

## 2. Sediment oxygen demand (bottom layer of each zone)
`aed_oxygen.F90:419-442`, `aed_sedflux.F90:680-681`

| equation | parameter | value | units | source |
|---|---|---|---|---|
| F_sed = Fsed_oxy · **min(3, fDO·fT)** | Fsed_oxy (SDF, Constant2D) | −40 (zone 1, < 6 m above bottom), −30 (zone 2) | mmol/m²/d | aed.nml `aed_sed_const2d` |
| fDO = O2/(Ksed_oxy + O2) | Ksed_oxy | 25 | mmol/m³ | aed.nml |
| fT = θ^(T−20) | theta_sed_oxy | 1.08 | - | aed.nml |
| zones | zone_heights | 6, 18 (12 m); 1.25, 3.5 (2.5 m) | m above bottom | glm3*.nml |

## 3. Phytoplankton (3 groups: diatom, dino, cyano)
`aed_phytoplankton.F90:966-985, 1004, 1210-1212`, `aed_bio_utils.F90:325-345, 594-614, 703`, `aed_util.F90:801-833`

| equation | parameter | diatom / dino / cyano | units | source |
|---|---|---|---|---|
| dO2 = **+GPP·PHY − k_fres·resp·PHY** (1 mol O2 per mol C, no O:C parameter) | - | - | - | code 1210-1212 |
| GPP = R_growth · fT · **min(fI, fN, fP)** · fSal | R_growth | 2.8 / 0.7 / 1.1 | /d | csv; dino from sweep |
| fT: **method 0 → fT = 1** | fT_Method | 0 / 0 / 1 | - | csv (LA values) |
| fT (method 1) = θ^(T−20) − θ^(k(T−a)) + b; 0 above T_max | theta_growth, T_std, T_opt, T_max | 1.06/1.08/1.06; 15/20/20; 20/27/28; 32/33/35 | -, °C | csv |
| fI (lightModel 0) = 1 + [E1(−I_b/I_K) − E1(−I_t/I_K)]/(extc·dz), layer-averaged | I_K | 10 / 25 / 25 | W/m² | csv |
| extc = extc_coef from GLM | Kw | 1.0 | /m | glm3.nml; placeholder |
| | bioshade_feedback | .false. | - | glm3.nml (phyto do not shade GLM heating) |
| fN = X_nmax(1 − X_nmin/IN)/(X_nmax − X_nmin) (Droop) | X_nmin, X_nmax | 0.02, 0.07 (all groups) | mol N/mol C | csv; simINDynamics 2 |
| fP likewise | X_pmin, X_pmax | 0.0005, 0.005 | mol P/mol C | csv; simIPDynamics 2 |
| fSal (salTol −3): multiplies GPP; = 1 from S_opt to S_maxsp | salTol, S_opt, S_maxsp | −3; 30; 90 | -, g/kg | csv (set this thread) |
| resp = R_resp · θ_resp^(T−20) | R_resp | 0.12 / 0.012 / 0.08 | /d | csv |
| | theta_resp | 1.07 / 1.06 / 1.05 | - | csv |
| fraction of resp that is true respiration (the rest goes to DOM/POM) | k_fres | 0.6 | - | csv |

## 4. Zooplankton
`aed_zooplankton.F90:582-592, 650-700`

| equation | parameter | value | units | source |
|---|---|---|---|---|
| **No direct O2 term.** Respired C goes to DOC (fexcr·resp·ZOO) and only uses O2 when that DOC is mineralised (section 5). | - | - | - | code: no flux on OXY_oxy |
| resp = Rresp_zoo · θ^(T−20) · fSal | Rresp_zoo | 0.08 | /d | aed_zoop_pars.nml (LA) |
| | theta_grz_zoo | 1.08 | - | same |
| | fexcr_zoo | 0.7 | - | same |
| fSal multiplies respiration | Smin, Smax, Sint | 0, 90, 10 | g/kg | Smax raised 35 → 90 in this thread |
| grazing (biomass, not O2) | Rgrz_zoo | 0.25 | /d | sweep best |

## 5. DOC mineralisation
`aed_organic_matter.F90:816, 872, 905-912, 1507-1508`

| equation | parameter | value | units | source |
|---|---|---|---|---|
| min = DOC · R_dom · θ^(T−20) · [fO + f_an·K/(K+O2)], with fO = O2/(K+O2) | Rdom_minerl | 0.02 | /d | aed.nml |
| **O2 sink = min · fO** (so fO appears twice; 1 mol O2 per mol C) | Kdom_minerl (= K) | 22.36 | mmol/m³ | aed.nml (LA) |
| anaerobic share min·(1 − fO) goes to denitrification (simDenitrification 1), not O2 | f_an | 0.6 | - | aed.nml |
| | theta_minerl | 1.07 | - | aed.nml |
| DOCr → DOC (no O2) at Rdomr_minerl; POC → DOC hydrolysis (no O2) | Rdomr_minerl, Rpoc_hydrol | 0.0001, 0.01 | /d | aed.nml |
| | doc_initial, docr_initial | 150, 2000 | mmol C/m³ | aed.nml; placeholders |

## 6. Nitrification (simple model, simN2O = 0)
`aed_nitrogen.F90:426, 504, 553, 849`

| equation | parameter | value | units | source |
|---|---|---|---|---|
| nitrif = NH4 · Rnitrif · O2/(Knitrif + O2) · θ^(T−20) | Rnitrif | 0.05 | /d | aed.nml |
| O2 sink = 2 · nitrif (Xon = 2, hard-coded) | Knitrif | 62.02 | mmol O2/m³ | aed.nml (LA) |
| | theta_nitrif | 1.08 | - | aed.nml |

## 7. CH4 oxidation
`aed_carbon.F90:454-462, 1199`

| equation | parameter | value | units | source |
|---|---|---|---|---|
| O2 sink = CH4 · Rch4ox · O2/(Kch4ox + O2) · vTch4ox^(T−20) (1:1 molar) | Rch4ox | 0.1 | /d | aed.nml |
| | Kch4ox | 0.2 | mmol/m³ | aed.nml |
| | vTch4ox | **1.2** (gives ×6 at 30 °C) | - | aed.nml (LA) |
| CH4 source: sediment | Fsed_ch4 (SDF) | 5 (zone 1), 1 (zone 2) | mmol/m²/d | aed.nml |

## 8. Inflow and mixing (GLM)

| term | parameter | value | units | source |
|---|---|---|---|---|
| inflow O2 | OXY_oxy in inflow_synthetic.csv | 220 | mmol/m³ | make_inflow.py |
| inflow | FLOW | 27 | m³/s | water balance (RUN_LOG sec. 21) |
| mixing | coef_mix_conv, coef_wind_stir, coef_mix_shear, coef_mix_turb, coef_mix_KH, coef_mix_hyp | 0.125, 0.23, 0.2, 0.51, 0.3, 0.5 | - | glm3.nml (GLM defaults) |
| surface fluxes | ce, ch, cd | 0.0013 | - | glm3.nml |
| initial O2 | wq_init_vals OXY | 402, 348, 311, 277, 277 | mmol/m³ | glm3.nml (miniDOT day 1) |

## Where the code differs from the earlier summary
1. **Sediment demand responds to O2 and T.** Constant2D marks Fsed_oxy as constant, so the code multiplies it by min(3, fDO·θ^(T−20)). It is not a fixed flux.
2. **Production uses min(fI, fN, fP)** (Liebig's law), not a product, and fSal multiplies GPP. O2 is 1:1 with carbon; there is no O:C ratio parameter.
3. **For diatoms and dinos, fT = 1** (fT_Method 0): their growth has no temperature dependence.
4. **Zooplankton respiration does not consume O2 directly.** It only does so through DOC.
5. **The DOC O2 sink has fO twice:** DOC·R_dom·θ^(T−20)·[fO + f_an(1−fO)]·fO. f_an sends the anaerobic part to denitrification, which uses NO3 and not O2.
6. **The Schmidt number clips salinity at 75**, and O_sat is the Riley & Skirrow fit. The piston model is Wanninkhof (1992) by default.
7. extc_coef is passed from GLM (Kw plus AED extinction terms). The GLM side of this was not checked in source (VERIFY).
