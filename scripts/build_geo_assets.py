#!/usr/bin/env python3
"""Map geometry for the site: site/assets/geo-regions.js and geo-provinces.js.

Run only if the boundaries change. Inputs:
  data/geo/italy_regions.json       20 regions, lon/lat rings (openpolis/geojson-italy, CC BY 4.0)
  data/generated/nuts3_paths.json   provinces as SVG paths, from build_nuts3_geo.py (Eurostat NUTS 2021)

The province paths were projected with a plain scaling (see build_nuts3_geo.py), so
they are turned back into lon/lat here and both maps share one projection.
"""
import json
import math
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
LON0, LON1, LAT0, LAT1 = 6.6267, 18.5204, 35.4930, 47.0917     # bounding box used by build_nuts3_geo.py


def area(r):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(r, r[1:] + r[:1])) / 2


def inside(p, ring):
    x, y, hit = p[0], p[1], False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def multipolygon(rings):
    """Outer rings clockwise and holes counter-clockwise, as d3-geo expects."""
    rings = [r[:-1] if r[0] == r[-1] else r for r in rings if len(r) > 3]
    rings.sort(key=lambda r: -abs(area(r)))
    polys = []
    for r in rings:
        parent = next((p for p in polys if inside(r[0], p[0])), None)
        (parent.append(r) if parent else polys.append([r]))
    orient = lambda r, cw: r if (area(r) < 0) == cw else r[::-1]
    close = lambda r: [[round(x, 3), round(y, 3)] for x, y in r + r[:1]]
    return {"type": "MultiPolygon", "coordinates": [[close(orient(r, i == 0)) for i, r in enumerate(p)] for p in polys]}


def write(name, features):
    fc = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"id": i}, "geometry": multipolygon(r)} for i, r in features]}
    out = ROOT / "site" / "assets" / f"geo-{name}.js"
    out.write_text(f"window.RNA_GEO=Object.assign(window.RNA_GEO||{{}},{{{name}:{json.dumps(fc, separators=(',', ':'))}}});\n", encoding="utf-8")
    print(f"{out.name}: {len(features)} areas, {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    regions = json.loads((ROOT / "data/geo/italy_regions.json").read_text())
    write("regions", [(r["id"], [[tuple(p) for p in ring] for ring in r["polys"]]) for r in regions])

    g = json.loads((ROOT / "data/generated/nuts3_paths.json").read_text())
    k = g["w"] / ((LON1 - LON0) * math.cos(math.radians((LAT0 + LAT1) / 2)))
    assert abs((LAT1 - LAT0) * k - g["h"]) < 1, "bounding box does not match nuts3_paths.json"
    lon = lambda x: LON0 + x / (k * math.cos(math.radians((LAT0 + LAT1) / 2)))
    lat = lambda y: LAT1 - y / k
    rings = lambda d: [[(lon(float(a)), lat(float(b))) for a, b in re.findall(r"(-?[\d.]+),(-?[\d.]+)", s)] for s in d.split("Z") if s.strip()]
    write("provinces", [(c, rings(d)) for c, d in g["paths"].items()])
