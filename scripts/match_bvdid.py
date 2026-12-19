#!/usr/bin/env python3
"""Match our firms (firms_all.csv, key=codice_fiscale / p.iva) to the
Orbis-style nuts_sectors files to retrieve BvD ID + NUTS + NACE sector.

Match key: codice_fiscale  <->  "VAT/Tax number" (and "European VAT number"
with the IT prefix stripped, as fallback).
"""
import csv, glob, os, sys, re

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(BASE), "data")
FIRMS = os.path.join(DATA, "firms_all.csv")
NUTS_GLOB = os.path.join(DATA, "nuts_sectors", "*.csv")
OUT = os.path.join(DATA, "firms_bvdid.csv")

RESTRICTED = "Data usage is restricted"

def norm_vat(v):
    """Normalise a VAT/tax string to a comparable p.iva key, else None."""
    if not v:
        return None
    v = v.strip()
    if not v or v.startswith(RESTRICTED):
        return None
    # strip leading country prefix (IT, GB, ...) ONLY from European VAT numbers,
    # i.e. two letters followed by all digits. Never strip a codice fiscale
    # (16 alphanumerics) — doing so would corrupt the key and risk collisions.
    m = re.match(r"^[A-Z]{2}(\d{2,})$", v)
    if m:
        v = m.group(1)
    v = v.strip()
    return v or None

# 1) Load our firms keyed by codice_fiscale -------------------------------
print("Loading firms_all.csv ...", file=sys.stderr)
firms = {}
with open(FIRMS, newline="", encoding="utf-8") as f:
    r = csv.DictReader(f)
    for row in r:
        cf = (row["codice_fiscale"] or "").strip()
        if cf:
            firms[cf] = row
print(f"  {len(firms):,} firms loaded", file=sys.stderr)

# 2) Stream nuts_sectors, collect bvdid/nuts/nace for matching VATs -------
# matched: codice_fiscale -> dict(company_name, bvdid, nuts2, nuts3, nace, matched_on)
matched = {}

def rank(bvd, cf_key):
    """Which of several Orbis records sharing a tax code is the company itself.
    0 its own ID (IT + tax code); 1 another ordinary ID; 2 an ID with '*', which
    has no address; 3 a branch (suffix 'B'): the branch's address, no patents."""
    if bvd == "IT" + cf_key:
        return 0
    return 3 if bvd.endswith("B") else 2 if "*" in bvd else 1

def consider(cf_key, bvd, name, nuts2, nuts3, nace, src):
    # The files are not read in order of size (the one with the largest companies
    # comes last), so "first record wins" used to pick branches: best rank wins.
    if cf_key in firms and bvd and (
            cf_key not in matched or rank(bvd, cf_key) < rank(matched[cf_key]["bvdid"], cf_key)):
        matched[cf_key] = {
            "bvdid": bvd,
            "orbis_name": name,
            "nuts2": nuts2,
            "nuts3": nuts3,
            "nace": nace,
        }

files = sorted(glob.glob(NUTS_GLOB))
print(f"Scanning {len(files)} nuts_sectors files ...", file=sys.stderr)
for i, path in enumerate(files, 1):
    last_bvd = last_name = last_n2 = last_n3 = last_nace = ""
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.reader(f)
        header = next(r, None)
        for row in r:
            if len(row) < 8:
                continue
            _, name, bvd, n2, n3, nace, evat, vat = row[:8]
            bvd = bvd.strip()
            if bvd:  # primary row
                last_bvd, last_name, last_n2, last_n3, last_nace = bvd, name, n2, n3, nace
            # which bvd applies to this row's VAT(s)
            bvd_use = bvd or last_bvd
            name_use = name or last_name
            n2_use = n2 or last_n2
            n3_use = n3 or last_n3
            nace_use = nace or last_nace
            for raw in (vat, evat):
                k = norm_vat(raw)
                if k:
                    consider(k, bvd_use, name_use, n2_use, n3_use, nace_use, path)
    if i % 10 == 0 or i == len(files):
        print(f"  {i}/{len(files)} files, {len(matched):,} firms matched so far",
              file=sys.stderr)

# 3) Write joined output --------------------------------------------------
print(f"Writing {OUT} ...", file=sys.stderr)
cols = ["codice_fiscale", "denominazione", "esl_eur", "n_concessioni",
        "regione", "ateco", "bvdid", "orbis_name", "nuts2", "nuts3", "nace"]
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(cols)
    for cf, frow in firms.items():
        m = matched.get(cf)
        if not m:
            continue
        w.writerow([cf, frow["denominazione"], frow["esl_eur"],
                    frow["n_concessioni"], frow["regione"], frow["ateco"],
                    m["bvdid"], m["orbis_name"], m["nuts2"], m["nuts3"], m["nace"]])

n_match = len(matched)
print(f"\nDone. {n_match:,} / {len(firms):,} firms matched "
      f"({100*n_match/len(firms):.1f}%) -> {OUT}", file=sys.stderr)
