#!/usr/bin/env python3
"""Compare two data/generated folders number by number.

  python3 scripts/compare_datamarts.py NEW_DIR OLD_DIR [--tol 0.002]

Lists of records are matched on their natural key (cf, car, mese, ...), not on
position. Prints, per file, how many numbers agree within the tolerance and the
largest gaps. Used to validate build_datamarts.py.
"""
import json
import pathlib
import sys

KEYS = ("cf", "car", "mese", "ateco", "conc", "bucket", "nace", "section", "nuts3", "nuts2", "id", "div", "tramite", "name", "regione")


def flat(x, p=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from flat(v, f"{p}/{k}")
    elif isinstance(x, list):
        seen = {}
        for i, v in enumerate(x):
            k = i
            if isinstance(v, dict):
                keys = ["regione", "cf"] if "reg_tot_mld" in v else ["regione", "mese"] if "dig_mld" in v else \
                    [a for a in KEYS if a in v][:1]
                k = "+".join(str(v[a]) for a in keys) or i
                seen[k] = seen.get(k, 0) + 1
                k = f"{k}#{seen[k]}" if seen[k] > 1 else k
            yield from flat(v, f"{p}[{k}]")
    elif isinstance(x, (int, float)) and not isinstance(x, bool):
        yield p, float(x)


if __name__ == "__main__":
    new, old = map(pathlib.Path, sys.argv[1:3])
    tol = float(sys.argv[sys.argv.index("--tol") + 1]) if "--tol" in sys.argv else 0.002
    for f in sorted(new.glob("*.json")):
        if not (old / f.name).exists():
            print(f"{f.name:24} (new file)")
            continue
        a, b = (dict(flat(json.loads((d / f.name).read_text()))) for d in (new, old))
        both = a.keys() & b.keys()
        bad = sorted(((abs(a[k] - b[k]), k) for k in both if abs(a[k] - b[k]) > max(tol, 1e-4 * abs(b[k]))), reverse=True)
        print(f"{f.name:24} {len(both)-len(bad):6}/{len(both):<6} agree · only new {len(a.keys()-b.keys())} · only old {len(b.keys()-a.keys())}")
        for d, k in bad[:4]:
            print(f"      {k[:100]}: new {a[k]:g} old {b[k]:g}")
