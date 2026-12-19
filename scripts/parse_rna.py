#!/usr/bin/env python3
"""Step A of the core ETL: raw RNA open-data XML -> one Parquet file per XML.

Reads every monthly dump in data/data_rna/, whether still zipped
(OpenData_*.zip, possibly holding several months) or already unpacked
(OpenData_Aiuti_YYYY_MM*.xml), and writes one row per STRUMENTO_AIUTO, i.e. per
(grant x component x instrument), keeping only the fields the site uses.

Incremental: an XML whose Parquet already exists (same name and size) is
skipped, so adding a month only parses that month. A month present both zipped
and unpacked is read once; if the two differ the script stops and says so.

The stage is large (~1 GB) and fully regenerable, so it lives outside the repo:
  RNA_STAGE=/some/dir python3 scripts/parse_rna.py [--workers N]
Default: ~/.cache/aiuti_stato/rna_stage
"""
import argparse
import glob
import os
import pathlib
import re
import sys
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed

import pyarrow as pa
import pyarrow.parquet as pq
from lxml import etree

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "data_rna"
STAGE = pathlib.Path(os.environ.get(
    "RNA_STAGE", pathlib.Path.home() / ".cache" / "aiuti_stato" / "rna_stage"))
NS = "{http://www.rna.it/RNA_aiuto/schema}"
MONTHLY = re.compile(r"OpenData_Aiuti_\d{4}_\d{2}(_\d{3})?\.xml$")

GRANT = {"CAR": "car", "TITOLO_MISURA": "titolo", "COD_CE_MISURA": "cod_ce",
         "SOGGETTO_CONCEDENTE": "conc", "COR": "cor", "DATA_CONCESSIONE": "data",
         "DENOMINAZIONE_BENEFICIARIO": "denom", "CODICE_FISCALE_BENEFICIARIO": "cf",
         "REGIONE_BENEFICIARIO": "regione"}
COMP = {"COD_PROCEDIMENTO": "cod_proc", "DES_PROCEDIMENTO": "des_proc",
        "COD_REGOLAMENTO": "cod_reg", "DES_REGOLAMENTO": "des_reg",
        "COD_OBIETTIVO": "cod_ob", "DES_OBIETTIVO": "des_ob",
        "SETTORE_ATTIVITA": "settore"}
STR_COLS = list(GRANT.values()) + list(COMP.values()) + ["cod_str", "des_str"]
SCHEMA = pa.schema([("gid", pa.int32())]
                   + [(c, pa.string()) for c in STR_COLS]
                   + [("esl", pa.float64()), ("nominale", pa.float64())])
FLUSH = 200_000


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return 0.0


def parse_one(job):
    name, size, zpath = job
    t0 = time.time()
    out = STAGE / f"{name[:-4]}__{size}.parquet"
    tmp = out.with_suffix(".tmp")
    cols = {f.name: [] for f in SCHEMA}
    writer = pq.ParquetWriter(tmp, SCHEMA, compression="zstd")
    tot = [0.0]

    def flush():
        if cols["gid"]:
            writer.write_table(pa.table(cols, schema=SCHEMA))
            for v in cols.values():
                v.clear()

    def add(gid, g, c, cod, des, esl, nom):
        cols["gid"].append(gid)
        for k in GRANT.values():
            cols[k].append(g.get(k))
        for k in COMP.values():
            cols[k].append(c.get(k))
        cols["cod_str"].append(cod)
        cols["des_str"].append(des)
        cols["esl"].append(esl)
        cols["nominale"].append(nom)
        tot[0] += esl

    fh = zipfile.ZipFile(zpath).open(name) if zpath else open(RAW / name, "rb")
    n = 0
    with fh:
        for _, a in etree.iterparse(fh, tag=NS + "AIUTO", recover=True, huge_tree=True):
            g, comps = {}, None
            for el in a:
                t = el.tag[len(NS):]
                if t in GRANT:
                    g[GRANT[t]] = el.text
                elif t == "COMPONENTI_AIUTO":
                    comps = el
            wrote = False
            for comp in (comps if comps is not None else ()):
                c, strs = {}, None
                for el in comp:
                    t = el.tag[len(NS):]
                    if t in COMP:
                        c[COMP[t]] = el.text
                    elif t == "STRUMENTI_AIUTO":
                        strs = el
                insts = list(strs) if strs is not None else []
                for s in insts:
                    d = {el.tag[len(NS):]: el.text for el in s}
                    add(n, g, c, d.get("COD_STRUMENTO"), d.get("DES_STRUMENTO"),
                        num(d.get("ELEMENTO_DI_AIUTO")), num(d.get("IMPORTO_NOMINALE")))
                if not insts:                       # component without instruments
                    add(n, g, c, None, None, 0.0, 0.0)
                wrote = True
            if not wrote:                           # grant without components
                add(n, g, {}, None, None, 0.0, 0.0)
            n += 1
            if len(cols["gid"]) >= FLUSH:
                flush()
            a.clear()
            while a.getprevious() is not None:
                del a.getparent()[0]
    flush()
    writer.close()
    tmp.rename(out)
    return name, n, tot[0], time.time() - t0


def jobs():
    """{xml name: (name, size, zip or None)}; unpacked files win over zips."""
    found = {}
    for z in sorted(glob.glob(str(RAW / "*.zip"))):
        for i in zipfile.ZipFile(z).infolist():
            if MONTHLY.fullmatch(i.filename):
                if i.filename in found:
                    sys.exit(f"{i.filename} is in two zips: {found[i.filename][2]} and {z}")
                found[i.filename] = (i.filename, i.file_size, z)
    for x in sorted(glob.glob(str(RAW / "*.xml"))):
        n = os.path.basename(x)
        if MONTHLY.fullmatch(n):
            size = os.path.getsize(x)
            if n in found and found[n][1] != size:   # e.g. a month first downloaded half way through
                sys.exit(f"{n} is there twice with different sizes: {size:,} bytes unpacked, "
                         f"{found[n][1]:,} inside {os.path.basename(found[n][2])}. Delete the older one.")
            found[n] = (n, size, None)
    return found


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 4) - 3))
    args = ap.parse_args()
    STAGE.mkdir(parents=True, exist_ok=True)
    found = jobs()
    want = {f"{n[:-4]}__{s}.parquet" for n, s, _ in found.values()}
    for p in STAGE.glob("*.parquet"):               # superseded versions of a month
        if p.name not in want:
            print(f"  stale, removed: {p.name}")
            p.unlink()
    todo = [j for j in found.values() if not (STAGE / f"{j[0][:-4]}__{j[1]}.parquet").exists()]
    todo.sort(key=lambda j: -j[1])
    print(f"{len(found)} XML files, {len(todo)} to parse "
          f"({sum(j[1] for j in todo)/1e9:.1f} GB), {args.workers} workers -> {STAGE}", flush=True)
    t0, done, n_tot, esl_tot = time.time(), 0, 0, 0.0
    with ProcessPoolExecutor(args.workers) as ex:
        for fut in as_completed([ex.submit(parse_one, j) for j in todo]):
            name, n, esl, dt = fut.result()
            done += 1
            n_tot += n
            esl_tot += esl
            print(f"  [{done}/{len(todo)}] {name}: {n:,} grants, {esl/1e9:.3f} mld, "
                  f"{dt:.0f}s (elapsed {time.time()-t0:.0f}s)", flush=True)
    print(f"DONE {n_tot:,} grants, {esl_tot/1e9:.3f} mld in {time.time()-t0:.0f}s")
