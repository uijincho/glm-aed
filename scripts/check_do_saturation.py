"""Was the Dryad DO salinity-corrected? Compare implied saturation (DO + AOU) with
Garcia & Gordon (1992) saturation at S = 0 and S = 72.

Usage: python scripts/check_do_saturation.py M1_dissolved_oxygen.nc
Implied saturation ~7-8 mg/L in summer -> freshwater (not corrected); ~4.5-5.5 -> corrected for ~72 g/kg.
"""
import sys
import numpy as np
import xarray as xr


def o2sat_mgl(T, S):
    """Garcia & Gordon 1992 (Benson-Krause fit, mL/L) -> mg/L."""
    Ts = np.log((298.15 - T) / (273.15 + T))
    A = [2.00907, 3.22014, 4.0501, 4.94457, -0.256847, 3.88767]
    B = [-6.24523e-3, -7.37614e-3, -1.0341e-2, -8.17083e-3]
    lnC = sum(a * Ts**i for i, a in enumerate(A)) + S * sum(b * Ts**i for i, b in enumerate(B)) - 4.88682e-7 * S**2
    return np.exp(lnC) * 1.42905


do = xr.open_dataset(sys.argv[1])
print(do)                                   # attributes may say it directly
for v in ("dissolved_oxygen", "AOU"):
    print(v, do[v].attrs)
sat = (do["dissolved_oxygen"] + do["AOU"]).values.ravel()
sat = sat[np.isfinite(sat)]
print("implied saturation DO+AOU (mg/L), p5/p50/p95:", np.round(np.percentile(sat, [5, 50, 95]), 2))
print("reference  T(C):   S=0    S=72")
for T in (20, 25, 30, 35):
    print(f"           {T:>4}:  {o2sat_mgl(T, 0):5.2f}  {o2sat_mgl(T, 72):5.2f}")
