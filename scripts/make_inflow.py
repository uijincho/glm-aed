"""Synthetic inflow for the Salton Sea water balance (constant flow, river salinity).

Usage: python scripts/make_inflow.py <Q_m3_per_s>   -> sims/salton_sea/bcs/inflow_synthetic.csv

Flow: constant, sized so the modelled level falls like the mooring depth (depth.nc 2.50 -> 2.12 m,
2024-05-18..09-03). Gauged rivers, 2012-2016 means (DWR SSMP Water Demand and Supply Study tech memo,
2017, Table 6): New 560, Alamo 800, Whitewater 55 cfs = 40 m3/s total.
Salinity: flow-weighted river salinity, same memo Table 2: New 3.0, Alamo 2.1, Whitewater 0.9 ppt -> 2.4.
Temperature: daily mean air temperature from bcs/met_salton.csv (PH).
WQ: OXY 220 mmol/m3 (~7 mg/L, PH); N, P = lake initial values (neutral, PH: river loads not modelled).
"""
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BCS = ROOT / "sims/salton_sea/bcs"
Q = float(sys.argv[1])
met = pd.read_csv(BCS / "met_salton.csv", parse_dates=["time"])
t = met.set_index("time")["AirTemp"].resample("D").mean()
days = pd.date_range("2024-05-17", "2024-09-04", freq="D")
t = t.reindex(days).interpolate(limit_direction="both")
out = pd.DataFrame({"time": days.strftime("%Y-%m-%d"), "FLOW": Q, "TEMP": t.round(2).values,
                    "SALT": 2.4, "OXY_oxy": 220.0, "NIT_amm": 10.7, "NIT_nit": 9.5, "PHS_frp": 1.3})
out.to_csv(BCS / "inflow_synthetic.csv", index=False)
print(f"wrote {BCS / 'inflow_synthetic.csv'}: FLOW = {Q} (GLM inflow units: m3/s, checked by level response)")
