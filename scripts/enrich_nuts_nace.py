"""
Join the Orbis NUTS/NACE attributes (from firms_bvdid.csv) back into the
dashboard datamarts.

Inputs  : firms_bvdid.csv  (codice_fiscale -> bvdid, nuts2, nuts3, nace + esl_eur)
Outputs (data/generated/):
    by_nace.json          — ESL & firm/concessione counts per NACE 4-digit code
    by_nace_section.json  — same rolled up to NACE section (A..U)
    by_nuts3.json         — ESL & counts per province (NUTS3)
    by_nuts2.json         — ESL & counts per region   (NUTS2)
    nuts_meta.json        — match coverage (firms & ESL, matched vs total)
    beneficiari_top.json  — enriched in place with bvdid/nuts2/nuts3/nace
"""
import csv, json, os
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BVD  = os.path.join(ROOT, "data", "firms_bvdid.csv")
ALL  = os.path.join(ROOT, "data", "firms_all.csv")
OUT  = os.path.join(ROOT, "data", "generated")

# NACE Rev.2 section letters by 2-digit division ------------------------------
def nace_section(div):
    try:
        d = int(div)
    except (TypeError, ValueError):
        return "N/D"
    for lo, hi, sec in [
        (1, 3, "A"), (5, 9, "B"), (10, 33, "C"), (35, 35, "D"),
        (36, 39, "E"), (41, 43, "F"), (45, 47, "G"), (49, 53, "H"),
        (55, 56, "I"), (58, 63, "J"), (64, 66, "K"), (68, 68, "L"),
        (69, 75, "M"), (77, 82, "N"), (84, 84, "O"), (85, 85, "P"),
        (86, 88, "Q"), (90, 93, "R"), (94, 96, "S"), (97, 98, "T"),
        (99, 99, "U"),
    ]:
        if lo <= d <= hi:
            return sec
    return "N/D"

# ─── Aggregate from matched firms ────────────────────────────────────────────
nace_esl   = defaultdict(float); nace_f = defaultdict(int); nace_c = defaultdict(int)
sec_esl    = defaultdict(float); sec_f  = defaultdict(int); sec_c  = defaultdict(int)
n3_esl     = defaultdict(float); n3_f   = defaultdict(int); n3_c   = defaultdict(int)
n2_esl     = defaultdict(float); n2_f   = defaultdict(int); n2_c   = defaultdict(int)
matched_esl = 0.0; matched_n = 0

# cf -> enrichment for beneficiari_top join
cf_enrich = {}

with open(BVD, newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        esl  = float(r["esl_eur"] or 0)
        nc   = int(float(r["n_concessioni"] or 0))
        nace = (r["nace"] or "").strip()
        n2   = (r["nuts2"] or "").strip() or "N/D"
        n3   = (r["nuts3"] or "").strip() or "N/D"
        matched_esl += esl; matched_n += 1

        cf_enrich[r["codice_fiscale"]] = {
            "bvdid": r["bvdid"], "nuts2": n2 if n2 != "N/D" else "",
            "nuts3": n3 if n3 != "N/D" else "", "nace": nace,
        }

        code = nace if nace else "N/D"
        nace_esl[code] += esl; nace_f[code] += 1; nace_c[code] += nc
        sec = nace_section(nace[:2]) if nace else "N/D"
        sec_esl[sec] += esl; sec_f[sec] += 1; sec_c[sec] += nc
        n3_esl[n3] += esl; n3_f[n3] += 1; n3_c[n3] += nc
        n2_esl[n2] += esl; n2_f[n2] += 1; n2_c[n2] += nc

# total ESL across all firms (for coverage %)
total_esl = 0.0; total_n = 0
with open(ALL, newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        total_esl += float(r["esl_eur"] or 0); total_n += 1

def _save(name, data):
    p = os.path.join(OUT, name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"  -> {name} ({os.path.getsize(p)/1024:.0f} KB)")

# ─── by_nace.json (4-digit, all codes with ESL>0, sorted desc) ───────────────
nace_list = [
    {"nace": k, "section": nace_section(k[:2]) if k != "N/D" else "N/D",
     "esl_mld": round(v / 1e9, 4),
     "pct": round(v / matched_esl * 100, 3),
     "n_firms": nace_f[k], "n_concessioni": nace_c[k]}
    for k, v in sorted(nace_esl.items(), key=lambda x: -x[1]) if v > 0
]
_save("by_nace.json", nace_list)

# ─── by_nace_section.json ────────────────────────────────────────────────────
sec_list = [
    {"section": k, "esl_mld": round(v / 1e9, 4),
     "pct": round(v / matched_esl * 100, 3),
     "n_firms": sec_f[k], "n_concessioni": sec_c[k]}
    for k, v in sorted(sec_esl.items(), key=lambda x: -x[1])
]
_save("by_nace_section.json", sec_list)

# ─── by_nuts3.json (provinces) ───────────────────────────────────────────────
n3_list = [
    {"nuts3": k, "esl_mld": round(v / 1e9, 4),
     "pct": round(v / matched_esl * 100, 3),
     "n_firms": n3_f[k], "n_concessioni": n3_c[k]}
    for k, v in sorted(n3_esl.items(), key=lambda x: -x[1]) if v > 0
]
_save("by_nuts3.json", n3_list)

# ─── by_nuts2.json (regions, NUTS coding) ────────────────────────────────────
n2_list = [
    {"nuts2": k, "esl_mld": round(v / 1e9, 4),
     "pct": round(v / matched_esl * 100, 3),
     "n_firms": n2_f[k], "n_concessioni": n2_c[k]}
    for k, v in sorted(n2_esl.items(), key=lambda x: -x[1]) if v > 0
]
_save("by_nuts2.json", n2_list)

# ─── nuts_meta.json (coverage caveat for the dashboard) ──────────────────────
meta = {
    "firms_total": total_n,
    "firms_matched": matched_n,
    "pct_firms_matched": round(100 * matched_n / total_n, 1),
    "esl_total_mld": round(total_esl / 1e9, 3),
    "esl_matched_mld": round(matched_esl / 1e9, 3),
    "pct_esl_matched": round(100 * matched_esl / total_esl, 1),
    "match_key": "codice_fiscale (p.iva) <-> Orbis VAT/Tax number",
    "source": "nuts_sectors/ (Orbis-style export: BvD ID, NUTS2/3, NACE Rev.2)",
}
_save("nuts_meta.json", meta)

# ─── enrich beneficiari_top.json in place ────────────────────────────────────
bt_path = os.path.join(OUT, "beneficiari_top.json")
bene = json.load(open(bt_path, encoding="utf-8"))
hit = 0
for b in bene:
    e = cf_enrich.get((b.get("cf") or "").strip())
    if e:
        b.update(e); hit += 1
    else:
        b.update({"bvdid": "", "nuts2": "", "nuts3": "", "nace": ""})
_save("beneficiari_top.json", bene)
print(f"  beneficiari_top: {hit}/{len(bene)} enriched with bvdid/nuts/nace")

print(f"\nCoverage: {matched_n:,}/{total_n:,} firms "
      f"({100*matched_n/total_n:.1f}%), "
      f"ESL {matched_esl/1e9:.1f}/{total_esl/1e9:.1f} mld "
      f"({100*matched_esl/total_esl:.1f}%)")
