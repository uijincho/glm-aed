"""Depth-area table for GLM from CDFW ds426 (1-ft bathymetric contours, Salton Sea, NGVD29 ft).

Usage: python scripts/make_hypsography.py <path/to/ds426.shp>
Source: California Department of Fish and Wildlife 2007, "Bathymetric Contours (1 foot) - Salton Sea
[ds426]", BIOS (from CH2M TIN xysalt02_tin), as cited in Arzeno-Soltero et al. 2026, J. Hydrol. 681:136726.
Area at each contour level = area of the union of the closed rings that level forms (polygonize).
Islands inside a ring count as water (small). Projection: NAD83 California Teale Albers (m).
Writes data/bathymetry/salton_hypsography_ds426.csv: elev_ft_ngvd29, elev_m, area_m2.
"""
import sys
from pathlib import Path
import shapefile                      # pyshp
from shapely.geometry import LineString
from shapely.ops import polygonize, unary_union

FT = 0.3048
r = shapefile.Reader(sys.argv[1])
lines = {}
for sh, rec in zip(r.shapes(), r.records()):
    parts = list(sh.parts) + [len(sh.points)]
    for a, b in zip(parts[:-1], parts[1:]):
        lines.setdefault(float(rec[0]), []).append(LineString(sh.points[a:b]))
rows = []
for z in sorted(lines):
    area = unary_union(list(polygonize(unary_union(lines[z])))).area
    rows.append((z, round(z * FT, 3), round(area)))
out = Path(__file__).resolve().parents[1] / "data/bathymetry/salton_hypsography_ds426.csv"
out.parent.mkdir(parents=True, exist_ok=True)
with open(out, "w") as f:
    f.write("elev_ft_ngvd29,elev_m,area_m2\n")
    for z, m, a in rows:
        f.write(f"{z:g},{m},{a}\n")
for z, m, a in rows:
    print(f"{z:7.0f} ft  {m:8.3f} m  {a/1e6:8.1f} km2")
print("wrote", out)
