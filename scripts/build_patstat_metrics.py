#!/usr/bin/env python3
"""Per-firm patent metrics from the PATSTAT Global 2026 Spring derivatives.

Heavy, run-once step. It scans the Dropbox derivative tables and writes two SMALL
cached files that scripts/build_innovation_data.py then reads instead of PATSTAT:

  data/patstat_firm_metrics.csv   one row per bvdid (counts of patent families)
  data/patstat_year_metrics.csv   one row per filing year (aid recipients' families)
  data/patstat_soe_year.csv       families per filing year, state-owned firms only
  data/patstat_meta.json          universe totals + the family-size distribution

Nothing else in the site build touches Dropbox. To drop these metrics entirely,
delete this script, the two csv files, and the block marked PATSTAT METRICS in
build_innovation_data.py.

Join chain: RNA firm (codice fiscale) -> bvdid (data/firms_bvdid.csv, from
match_bvdid.py) -> g_orbis/orbis_patstat_correspondence.csv -> docdb_family_id
-> the family-level tables of layers b and c.

Metrics built
  size      n_appln_in_family (FamilyInfo_base): applications per family, the
            standard market-coverage / value proxy. A family filed in six
            jurisdictions is not the same object as a single domestic filing.
  green     cleantech flags. A family counts as GREEN if it appears in the IEA
            Clean Energy Technology Guide domain, or carries a Clean* label in
            the EnergyEnv domain. DIRTY = fossil / dirty electricity or transport.
            The two are not exclusive: a family can carry both.
  collab    co-application (nb_applicants_calculated >= 2) and, among those,
            whether a public research applicant (university, hospital, public
            research body) is on the family.

Requires duckdb (pip install duckdb) and the Dropbox derivatives materialised
locally -- the files listed in SOURCES below are ~20 GB in total. Only
correspondence, base, persons, IEA and EnergyEnv are needed.
"""
import json
import pathlib
import sys

import duckdb

ROOT = pathlib.Path(__file__).resolve().parent.parent
PATSTAT = pathlib.Path(
    "/Users/salvatorefinizio/Library/CloudStorage/Dropbox/PATSTAT_derivatives"
    "/PATSTATGlobal2026Spring_derivatives"
)

SOURCES = {
    "corr": PATSTAT / "g_orbis/orbis_patstat_correspondence.csv",
    "base": PATSTAT / "b_familyinfo/FamilyInfo_base.csv",
    "persons": PATSTAT / "b_familyinfo/FamilyInfo_persons.csv",
    "iea": PATSTAT / "c_classification/IEA_FamilyInfo_withTech.csv",
    "energyenv": PATSTAT / "c_classification/EnergyEnv_FamilyInfo_withTech.csv",
}

# The pipeline's own CSV dialect. Never let the reader sniff it: the sniffer
# samples the first ~20k rows and a file whose first quoted field sits deep in
# the file then blows up on the column count (the PATSTAT_fun 2026-07-22 crash).
DIALECT = "delim=',', quote='\"', escape='\"'"

# EnergyEnv TechFlag tokens (the sorted union of Aggregate, CleanDirtyLabels and
# Sector on every strategy row that matched the family).
CLEAN_TOKENS = ["Clean Electricity", "Clean Transportation", "Other Clean"]
DIRTY_TOKENS = ["Dirty Electricity", "Dirty Transportation", "Supply Fossil Fuels"]
# PATSTAT applicant sectors that mean public research.
PUBLIC_SECTORS = ["UNIVERSITY", "HOSPITAL", "GOV NON-PROFIT"]


def read(key, columns):
    """A projected, dialect-pinned scan of one derivative table.

    all_varchar + an explicit column list, never a partial `columns=` schema:
    declaring 4 columns for an 81-column file is the layer-i crash of 2026-07-22.
    DuckDB pushes the projection down, so only these columns are materialised.
    """
    return (
        f"SELECT {', '.join(columns)} FROM read_csv('{SOURCES[key]}', "
        f"{DIALECT}, header=true, all_varchar=true)"
    )


def any_token(col, tokens):
    """SQL: does the comma-separated `col` contain any of `tokens` as an item?"""
    tests = [f"list_contains(str_split({col}, ','), '{t}')" for t in tokens]
    return "(" + " OR ".join(tests) + ")"


def main():
    missing = [str(p) for p in SOURCES.values() if not p.exists()]
    if missing:
        sys.exit("missing PATSTAT sources:\n  " + "\n  ".join(missing))

    con = duckdb.connect()
    con.execute("SET memory_limit='8GB'; SET threads=4;")

    # 1) our bvdids ---------------------------------------------------------
    con.execute(f"""
        CREATE TABLE ours AS
        SELECT DISTINCT bvdid FROM read_csv('{ROOT}/data/firms_bvdid.csv',
            {DIALECT}, header=true, all_varchar=true)
        WHERE bvdid IS NOT NULL AND bvdid <> ''
          -- individuals (16-character fiscal code) are left out: the correspondence
          -- links them to patents by personal name alone, i.e. mostly to namesakes
          AND length(codice_fiscale) <> 16
    """)
    n_ours = con.execute("SELECT count(*) FROM ours").fetchone()[0]
    print(f"bvdid in firms_bvdid.csv: {n_ours:,}", flush=True)

    # 2) firm -> family links (applicant route only, one row per pair) ------
    print("scanning orbis correspondence (4.6 GB) ...", flush=True)
    con.execute(f"""
        CREATE TABLE links AS
        SELECT DISTINCT c.bvdid, CAST(c.docdb_family_id AS BIGINT) AS fam
        FROM ({read('corr', ['bvdid', 'docdb_family_id'])}) c
        JOIN ours USING (bvdid)
        WHERE c.docdb_family_id IS NOT NULL AND c.docdb_family_id <> ''
    """)
    n_links, n_firms, n_fams = con.execute(
        "SELECT count(*), count(DISTINCT bvdid), count(DISTINCT fam) FROM links"
    ).fetchone()
    print(f"  links {n_links:,} | patenting firms {n_firms:,} | families {n_fams:,}",
          flush=True)

    # 3) family attributes, each a semi-join against that small family set ---
    print("reading FamilyInfo_base (5.0 GB) ...", flush=True)
    con.execute(f"""
        CREATE TABLE fam_base AS
        SELECT CAST(b.docdb_family_id AS BIGINT) AS fam,
               COALESCE(TRY_CAST(b.n_appln_in_family AS INT), 1) AS n_appln,
               TRY_CAST(b.earliest_filing_year AS INT) AS year
        FROM ({read('base', ['docdb_family_id', 'n_appln_in_family',
                             'earliest_filing_year'])}) b
        SEMI JOIN links ON CAST(b.docdb_family_id AS BIGINT) = links.fam
    """)

    print("reading FamilyInfo_persons (5.1 GB) ...", flush=True)
    con.execute(f"""
        CREATE TABLE fam_persons AS
        SELECT CAST(p.docdb_family_id AS BIGINT) AS fam,
               COALESCE(TRY_CAST(p.nb_applicants_calculated AS DOUBLE), 1) >= 2
                   AS co_appl,
               {any_token('p.applicants_sectors', PUBLIC_SECTORS)} AS has_public
        FROM ({read('persons', ['docdb_family_id', 'nb_applicants_calculated',
                                'applicants_sectors'])}) p
        SEMI JOIN links ON CAST(p.docdb_family_id AS BIGINT) = links.fam
    """)

    print("reading the two cleantech domains ...", flush=True)
    con.execute(f"""
        CREATE TABLE fam_iea AS
        SELECT DISTINCT CAST(i.docdb_family_id AS BIGINT) AS fam
        FROM ({read('iea', ['docdb_family_id'])}) i
        SEMI JOIN links ON CAST(i.docdb_family_id AS BIGINT) = links.fam
    """)
    con.execute(f"""
        CREATE TABLE fam_ee AS
        SELECT CAST(e.docdb_family_id AS BIGINT) AS fam,
               {any_token('e.TechFlag', CLEAN_TOKENS)} AS clean,
               {any_token('e.TechFlag', DIRTY_TOKENS)} AS dirty,
               list_contains(str_split(e.TechFlag, ','), 'Adaptation') AS adapt
        FROM ({read('energyenv', ['docdb_family_id', 'TechFlag'])}) e
        SEMI JOIN links ON CAST(e.docdb_family_id AS BIGINT) = links.fam
    """)

    # 4) one row per family, all flags resolved -----------------------------
    con.execute("""
        CREATE TABLE fam AS
        SELECT l.fam,
               COALESCE(b.n_appln, 1)                        AS n_appln,
               b.year                                        AS year,
               COALESCE(p.co_appl, FALSE)                    AS co_appl,
               COALESCE(p.co_appl AND p.has_public, FALSE)   AS pub_collab,
               (i.fam IS NOT NULL)                           AS iea,
               COALESCE(e.clean, FALSE)                      AS clean,
               COALESCE(e.dirty, FALSE)                      AS dirty,
               COALESCE(e.adapt, FALSE)                      AS adapt,
               (i.fam IS NOT NULL OR COALESCE(e.clean, FALSE)) AS green
        FROM (SELECT DISTINCT fam FROM links) l
        LEFT JOIN fam_base    b ON b.fam = l.fam
        LEFT JOIN fam_persons p ON p.fam = l.fam
        LEFT JOIN fam_iea     i ON i.fam = l.fam
        LEFT JOIN fam_ee      e ON e.fam = l.fam
    """)

    # 5) per-firm aggregate --------------------------------------------------
    con.execute(f"""
        COPY (
            SELECT l.bvdid,
                   count(*)                                   AS n_fam,
                   sum(f.n_appln)                             AS n_appln,
                   sum(CASE WHEN f.n_appln >= 2 THEN 1 ELSE 0 END) AS n_fam_multi,
                   sum(CASE WHEN f.green  THEN 1 ELSE 0 END)  AS n_green,
                   sum(CASE WHEN f.iea    THEN 1 ELSE 0 END)  AS n_iea,
                   sum(CASE WHEN f.clean  THEN 1 ELSE 0 END)  AS n_clean,
                   sum(CASE WHEN f.dirty  THEN 1 ELSE 0 END)  AS n_dirty,
                   sum(CASE WHEN f.adapt  THEN 1 ELSE 0 END)  AS n_adapt,
                   sum(CASE WHEN f.co_appl    THEN 1 ELSE 0 END) AS n_coappl,
                   sum(CASE WHEN f.pub_collab THEN 1 ELSE 0 END) AS n_pubcollab
            FROM links l JOIN fam f USING (fam)
            GROUP BY 1 ORDER BY n_fam DESC
        ) TO '{ROOT}/data/patstat_firm_metrics.csv' (HEADER, DELIMITER ',')
    """)

    # 6) filing-year series over the same families ---------------------------
    con.execute(f"""
        COPY (
            SELECT year,
                   count(*)                                  AS n_fam,
                   sum(CASE WHEN green THEN 1 ELSE 0 END)    AS n_green,
                   sum(CASE WHEN iea   THEN 1 ELSE 0 END)    AS n_iea,
                   sum(CASE WHEN dirty THEN 1 ELSE 0 END)    AS n_dirty,
                   sum(CASE WHEN adapt THEN 1 ELSE 0 END)    AS n_adapt
            FROM fam WHERE year BETWEEN 1900 AND 2026
            GROUP BY 1 ORDER BY 1
        ) TO '{ROOT}/data/patstat_year_metrics.csv' (HEADER, DELIMITER ',')
    """)
    # ...and over the families of the state-owned perimeter (soe.json)
    soe = [x["cf"] for x in json.loads((ROOT / "data/generated/soe.json").read_text())["top_bene"]]
    soe.append("05617841001")            # Enel Produzione, counted with Enel
    con.execute(f"""
        COPY (
            SELECT f.year, count(DISTINCT f.fam) AS n_fam
            FROM fam f JOIN links l ON l.fam = f.fam
            JOIN read_csv('{ROOT}/data/firms_bvdid.csv', {DIALECT}, header=true, all_varchar=true) b
              ON b.bvdid = l.bvdid
            WHERE b.codice_fiscale IN ({','.join(repr(c) for c in soe)}) AND f.year BETWEEN 1990 AND 2024
            GROUP BY f.year ORDER BY f.year
        ) TO '{ROOT}/data/patstat_soe_year.csv' (HEADER, DELIMITER ',')
    """)

    # 7) universe totals + family-size distribution --------------------------
    keys = ["n_fam", "n_appln", "green", "iea", "clean", "dirty", "adapt",
            "coappl", "pubcollab", "multi"]
    tot = dict(zip(keys, con.execute("""
        SELECT count(*), sum(n_appln), sum(green::INT), sum(iea::INT),
               sum(clean::INT), sum(dirty::INT), sum(adapt::INT),
               sum(co_appl::INT), sum(pub_collab::INT),
               sum(CASE WHEN n_appln >= 2 THEN 1 ELSE 0 END)
        FROM fam
    """).fetchone()))
    tot["size_dist"] = dict(con.execute("""
        SELECT CASE WHEN n_appln = 1 THEN '1'
                    WHEN n_appln <= 3 THEN '2-3'
                    WHEN n_appln <= 9 THEN '4-9'
                    ELSE '10+' END AS bucket, count(*)
        FROM fam GROUP BY 1
    """).fetchall())
    (ROOT / "data/patstat_meta.json").write_text(
        json.dumps(tot, separators=(",", ":")))

    labels = {"n_fam": "families", "n_appln": "applications", "green": "green",
              "iea": "  of which IEA cleantech", "clean": "  of which EnergyEnv clean",
              "dirty": "dirty (fossil)", "adapt": "adaptation", "coappl": "co-applied",
              "pubcollab": "  with public research", "multi": "multi-jurisdiction"}
    print("\ndistinct families of aid recipients:")
    for k, lab in labels.items():
        pct = f"  ({tot[k] / tot['n_fam'] * 100:5.1f}%)" if k != "n_appln" else ""
        print(f"  {lab:<28} {tot[k]:>10,}{pct}")
    print(f"  family size: {tot['size_dist']}")
    print("\nwrote data/patstat_{firm_metrics.csv,year_metrics.csv,meta.json}")


if __name__ == "__main__":
    main()
