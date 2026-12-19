#!/usr/bin/env python3
"""Step B of the core ETL: Parquet stage (parse_rna.py) -> data/generated/*.json.

Rebuilds every register-only datamart, plus data/firms_all.csv (one row per
beneficiary, the input of match_bvdid.py). The original ETL was never versioned;
this one was reverse-engineered from its outputs and validated against them:

  python3 scripts/build_datamarts.py --until 2026-03 --legacy-rules --out /tmp/x
  python3 scripts/compare_datamarts.py /tmp/x <old data/generated>

reproduces the files published in July 2026. Without --legacy-rules four
classification defects of the original are corrected (see RULES below).

Conventions
  - a grant (concessione) is one <AIUTO>; counts ignore grants with ESL = 0;
  - the month is the month of DATA_CONCESSIONE;
  - sector / objective / legal basis / instrument totals are by component row,
    so counts by category can exceed the number of grants;
  - green and digital tags are per grant: one matching component tags it all;
  - regional maps use single-region grants only;
  - beneficiary name, region and sector are those of its latest grant.
"""
import argparse
import collections
import csv
import json
import os
import pathlib
import re
import time

import duckdb

ROOT = pathlib.Path(__file__).resolve().parent.parent
STAGE = pathlib.Path(os.environ.get(
    "RNA_STAGE", pathlib.Path.home() / ".cache" / "aiuti_stato" / "rna_stage"))
# Data-entry anomalies: out of the rankings of firms, in totals and maps. BAR.MA snc and Vercelli srl
ANOMALIES = ("02408030274", "02134220025")
# Terna's capacity market and storage (MACSE) schemes: RNA gives them a residual
# objective, the site shows them under energy (electricity-system adequacy)
CAPACITY_MARKET, MACSE = "12527", "35957"

# Enel Produzione (100% Enel Italia, itself 100% Enel) is counted with Enel in every
# total and ranking. The raw tax code stays in cf0 / denom0, used for firms_all.csv.
GROUP = {"05617841001": "00811720580"}
GROUP_NAME = {"00811720580": "ENEL - SPA (CON ENEL PRODUZIONE S.P.A.)"}

# ── RULES ────────────────────────────────────────────────────────────────────
# NACE Rev.2 section letter from the 2-digit division. From 2025 the register
# mixes NACE 2 and NACE 2.1, whose letters differ (software J.62 -> K.62, R&D
# M.72 -> N.72): the division number is stable, the letter is not.
SECTIONS = [(1, 3, "A"), (5, 9, "B"), (10, 33, "C"), (35, 35, "D"), (36, 39, "E"),
            (41, 43, "F"), (45, 47, "G"), (49, 53, "H"), (55, 56, "I"), (58, 63, "J"),
            (64, 66, "K"), (68, 68, "L"), (69, 75, "M"), (77, 82, "N"), (84, 84, "O"),
            (85, 85, "P"), (86, 88, "Q"), (90, 93, "R"), (94, 96, "S"), (97, 98, "T"),
            (99, 99, "U")]


def divisions(settore, legacy):
    """All divisions in SETTORE_ATTIVITA: the field can list several sectors.
    The first one classifies the component; any of them can trigger a tag."""
    out = []
    for letter, d in re.findall(r"([A-Z])\.(\d\d)", settore or ""):
        if not legacy:
            letter = next((s for lo, hi, s in SECTIONS if lo <= int(d) <= hi), None)
        if letter:
            out.append(f"{letter}.{d}")
    return out or ["N/D"]


def instrument(s):
    s = (s or "").lower()
    if "garanzia" in s: return "GUARANTEE"
    if "rischio" in s: return "RISK_FINANCE"
    if "prestito" in s or "anticipo rimborsabile" in s: return "LOAN"
    if "fiscal" in s or "esenzione" in s or "agevolazione" in s: return "TAX_CREDIT"
    return "GRANT"


def legal_basis(s):
    s = (s or "").lower()
    if "de minimis" in s: return "DE_MINIMIS"
    if "covid" in s: return "COVID_TF"
    if "crisi ucraina" in s: return "UKRAINE_TF"
    if "esenzione generale per categoria" in s: return "GBER"
    if "sieg" in s: return "SIEG"
    return "OTHER_NOTIFIED"


def is_crisis(s):
    """Temporary crisis frameworks: COVID, Ukraine and, from 2026, Middle East."""
    return bool(re.search(r"covid|crisi ucraina|crisi medio oriente", (s or "").lower()))


def objective(s, legacy):
    """One of 16 objectives. The original used plain substrings, so 'formazione'
    caught 'trasFORMAZIONE di prodotti agricoli' and 'sport' caught
    'eSPORTazione' and 'traSPORTi'. It also filed Nuova Sabatini (art. 15,
    investment aid to SMEs) under employment in one chart and under enterprise
    in another: it is enterprise here."""
    s = (s or "").lower()
    if not legacy:
        if "trasformazione di prodotti agricoli" in s or "trasporti" in s: return "SECTORAL"
        if "esportazione" in s: return "OTHER"
        if "investimenti e all'occupazione in favore delle pmi" in s: return "SME"
    for k, words in [
            ("CRISIS_RESPONSE", ["grave turbamento"]),
            ("RESCUE", ["salvataggio", "ristrutturazione", "chiusura"]),
            ("BROADBAND", ["banda larga"]), ("R_D", ["ricerca"]),
            ("RISK_FINANCE", ["finanziamento del rischio"]),
            ("OTHER", ["infrastrutture energetiche", "aeroport"]),
            ("ENVIRONMENT", ["ambient", "energia", "energetic"]),
            ("TRAINING", ["formazione"]),
            ("EMPLOYMENT", ["occupazione", "lavorator", "assunzione"]),
            ("CULTURE", ["cultura", "audiovisiv", "conservazione del patrimonio"]),
            ("SPORT_LEISURE", ["sport"]), ("SIEG", ["sieg"]),
            ("DISASTER", ["calamit"]), ("REGIONAL", ["regional"]),
            ("SME", ["pmi"]), ("SECTORAL", ["settoriale"])]:
        if k == "OTHER" and s.startswith("aiuti per la tutela"):
            continue                              # GBER art. 48 stays environmental
        if any(w in s for w in words):
            return k
    return "OTHER"


MACRO = {
    "Risposta alle crisi": ["CRISIS_RESPONSE", "RESCUE"],
    "Imprese, innovazione, digitale": ["SME", "R_D", "RISK_FINANCE", "BROADBAND"],
    "Ambiente ed energia": ["ENVIRONMENT"],
    "Coesione territoriale e calamità": ["REGIONAL", "DISASTER"],
    "Lavoro e capitale umano": ["EMPLOYMENT", "TRAINING"],
    "Cultura, sport e servizi (SIEG)": ["CULTURE", "SPORT_LEISURE", "SIEG"],
    "Settoriale e residuo": ["SECTORAL", "OTHER"],
}
MACRO_OF = {b: m for m, bs in MACRO.items() for b in bs}

GREEN_DIV = {"D.35", "B.06", "C.19", "C.27", "E.36", "E.38", "F.43"}
DIGITAL_DIV = {"J.58", "J.59", "J.60", "J.61", "J.62", "J.63", "M.72"}
GREEN_STRICT = r"rinnovabil|efficienza|emission|circolar"


def green_kw(s, legacy):
    # legacy: only 'efficien', so the broad definition left out grants that the
    # strict one includes (renewables outside the energy sector, e.g. on farms)
    return bool(re.search(r"efficien" if legacy
                          else GREEN_STRICT + r"|efficien|decarbon|idrogeno", s))


def digital_kw(s, legacy):
    # legacy: 'AI' matched the Italian preposition 'ai' ("ovviare ai danni...")
    return bool(re.search(r"\bai\b" if legacy else
                          r"digital|banda (ultra ?)?larga|industria 4\.0|transizione 5\.0|"
                          r"intelligenza artificiale|\bcloud\b|\bict\b", s))


MACRO_SECTOR = {"C": "Manifattura", "G": "Commercio", "F": "Costruzioni", "D": "Energia",
                "I": "Turismo", "H": "Trasporti", "J": "ICT/Media", "Q": "Sanità",
                "A": "Agricoltura", "K": "Servizi", "L": "Servizi", "M": "Servizi",
                "N": "Servizi"}                   # everything else: Altri

GRANTOR = [(r"mediocredito centrale", "MedioCredito Centrale SpA"),
           (r"^sace\b", "SACE SpA"), (r"^agenzi[ae] delle entrate$", "Agenzia delle Entrate"),
           (r"^inps$", "INPS"), (r"^gse\b", "GSE — Gestore Servizi Energetici SpA"),
           (r"^terna\b", "Terna SpA"), (r"servizi energetici e ambientali", "CSEA — Cassa Servizi Energetici e Ambientali"),
           (r"acquirente unico", "Acquirente Unico SpA")]
GRANTOR_NEW = [(r"\binvitalia\b", "Invitalia SpA"), (r"^infratel\b", "Infratel Italia SpA"),
               (r"^simest\b", "SIMEST")]


def grantor(s, legacy):
    low = (s or "").strip().lower()
    for rx, name in GRANTOR + ([] if legacy else GRANTOR_NEW):
        if re.search(rx, low) and not (legacy and low == "agenzie delle entrate"):
            return name
    return (s or "").strip()


REG = {"Abruzzo": "ABR", "Basilicata": "BAS", "Calabria": "CAL", "Campania": "CAM",
       "Emilia-Romagna": "EMR", "Friuli-Venezia Giulia": "FVG", "Lazio": "LAZ", "Liguria": "LIG",
       "Lombardia": "LOM", "Marche": "MAR", "Molise": "MOL", "Piemonte": "PIE",
       "Provincia Autonoma di Bolzano/Bozen": "BZ", "Provincia Autonoma di Trento": "TN",
       "Puglia": "PUG", "Sardegna": "SAR", "Sicilia": "SIC", "Toscana": "TOS", "Umbria": "UMB",
       "Valle d'Aosta/Vallée d'Aoste": "VDA", "Veneto": "VEN"}
REG20 = {**{v: v for v in REG.values()}, "BZ": "TAA", "TN": "TAA"}


# ── load ─────────────────────────────────────────────────────────────────────
def load(until, legacy, db):
    pathlib.Path(db).unlink(missing_ok=True)
    con = duckdb.connect(db)
    # spill next to the stage, never in the (OneDrive-synced) repo
    con.execute(f"set temp_directory='{STAGE}/tmp'; set memory_limit='8GB'; set threads=8; set preserve_insertion_order=false")
    con.execute(f"""create temp view raw as select
        replace(regexp_extract(filename,'OpenData_Aiuti_(\\d{{4}}_\\d{{2}})',1),'_','-') as m,
        hash(regexp_extract(filename,'OpenData_Aiuti_(.*?)__',1), gid) as gk,
        file_row_number as rn, * exclude (filename, file_row_number)
        from read_parquet('{STAGE}/*.parquet', filename=true, file_row_number=true)
        where m <= '{until}'""")

    def dim(name, col, fields, fn):
        vals = [r[0] for r in con.sql(f"select distinct {col} from raw").fetchall()]
        con.execute(f"create table {name} (k varchar, {fields})")
        n = fields.count(",") + 2
        con.executemany(f"insert into {name} values ({','.join('?' * n)})",
                        [(v, *fn(v)) for v in vals])

    dim("d_set", "settore", "div varchar, gsec boolean, dsec boolean",
        lambda v: (lambda d: (d[0], bool(GREEN_DIV & set(d)), bool(DIGITAL_DIV & set(d))))(divisions(v, legacy)))
    dim("d_reg", "des_reg", "legal varchar, crisis boolean",
        lambda v: (legal_basis(v), is_crisis(v) if not legacy
                   else legal_basis(v) in ("COVID_TF", "UKRAINE_TF")))
    dim("d_str", "des_str", "instr varchar, x int", lambda v: (instrument(v), 0))
    dim("d_ob", "des_ob", "bucket varchar, kg boolean, ks boolean, kd boolean",
        lambda v: (objective(v, legacy), green_kw((v or "").lower(), legacy),
                   bool(re.search(GREEN_STRICT, (v or "").lower())),
                   digital_kw((v or "").lower(), legacy)))
    dim("d_conc", "conc", "grantor varchar, x int", lambda v: (grantor(v, legacy), 0))
    eq = "is not distinct from"
    con.execute("""create table c as select car, arg_max(titolo, "data") as titolo from raw group by car""")
    cf, denom = "cf", "denom"
    if not legacy:
        members = {k: v for k, v in GROUP.items()} | {v: v for v in GROUP.values()}
        cf = "case cf " + " ".join(f"when '{k}' then '{v}'" for k, v in GROUP.items()) + " else cf end"
        denom = "case cf " + " ".join(f"when '{k}' then '{GROUP_NAME[v]}'" for k, v in members.items()) + " else denom end"
    con.execute(f"""create table r as select raw.gk, rn, m, substr(m,1,4) as y, car,
        grantor as conc, {denom} as denom, {cf} as cf, denom as denom0, cf as cf0, regione, "data"::date as d, div, gsec or kg as green, ks as strict,
        dsec or kd as digital, legal, crisis, instr, bucket, regexp_matches(coalesce(des_ob,''),'progetto di comune interesse europeo') as ipcei,
        des_reg, esl, count(*) over (partition by raw.gk) = 1 as one
        from raw join d_set on settore {eq} d_set.k join d_reg on des_reg {eq} d_reg.k
        join d_str on des_str {eq} d_str.k join d_ob on des_ob {eq} d_ob.k
        join d_conc on raw.conc {eq} d_conc.k""")
    n0, n1 = con.sql("select (select count(*) from raw), (select count(*) from r)").fetchone()
    assert n0 == n1, (n0, n1)
    first = ["cf0", "denom0", "m", "y", "car", "conc", "denom", "cf", "regione", "d", "div"]
    con.execute(f"""create table g as
        select gk, {', '.join(first)}, green, strict, digital, ipcei, crisis, esl from r where one
        union all select gk, {', '.join(f'arg_min({c}, rn) as {c}' for c in first)},
        bool_or(green), bool_or(strict), bool_or(digital), bool_or(ipcei), arg_min(crisis, rn), sum(esl)
        from r where not one group by gk""")
    return con


# ── datamarts ────────────────────────────────────────────────────────────────
def build(con, out, old, legacy, firms_csv):
    q = lambda s: con.execute(s).fetchall()
    mld = lambda v, n=4: round((v or 0) / 1e9, n)

    def save(name, data, indent=None):
        # keep the layout a file already has, so that git diffs stay readable
        prev = (old / name).read_text(encoding="utf-8")[:40] if (old / name).exists() else None
        if prev is not None:
            indent = (len(prev.split("\n")[1]) - len(prev.split("\n")[1].lstrip())) if "\n" in prev else None
        (out / name).write_text(json.dumps(data, ensure_ascii=False, indent=indent), encoding="utf-8")

    def nested(rows, n=3):
        d = {}
        for a, b, v in rows:
            d.setdefault(a, {})[b] = mld(v, n)
        return d

    tot, n, m0, m1, nm, d1, eg, es, ed, ng = q("""select fsum(esl), count(*) filter (esl>0), min(m), max(m),
        count(distinct m), max(d)::varchar, sum(esl) filter (green), sum(esl) filter (strict),
        sum(esl) filter (digital), count(*) filter (green and esl>0) from g""")[0]
    pct = lambda v, dec=2: round(100 * (v or 0) / tot, dec)
    save("meta.json", {
        "totale_concessioni": n, "totale_esl": round(tot, 2), "totale_esl_mld": mld(tot, 3),
        "esl_green_mld": mld(eg, 3), "pct_green": pct(eg), "esl_green_strict_mld": mld(es, 3),
        "n_green": ng, "esl_digital_mld": mld(ed, 3), "pct_digital": pct(ed),
        "data_min": m0, "data_max": m1, "ultima_concessione": d1, "n_mesi": nm,
        "generato": time.strftime("%Y-%m-%dT%H:%M:%S")}, 2)

    # yearly totals and the few aggregates that only the pages use
    years = [y for y, in q("select distinct y from g order by y")]
    save("yearly.json", {y: {"esl": mld(a), "green": mld(b), "strict": mld(c), "digital": mld(d), "n": k}
                         for y, a, b, c, d, k in q("""select y, sum(esl), sum(esl) filter (green), sum(esl) filter (strict),
            sum(esl) filter (digital), count(*) filter (esl>0) from g group by y order by y""")}, 1)

    save("by_regione_mese.json", [
        {"regione": a, "mese": b, "esl_mld": mld(e), "green_mld": mld(gr), "dig_mld": mld(di), "n": k}
        for a, b, e, gr, di, k in q("""select regione, m, fsum(esl), fsum(esl) filter (green), fsum(esl) filter (digital),
            count(*) from g where esl>0 group by 1,2 order by 1,2""")])
    save("green_monthly.json", [{"mese": a, "broad_mld": mld(b), "strict_mld": mld(c)} for a, b, c in q(
        "select m, sum(esl) filter (green), sum(esl) filter (strict) from g group by m order by m")])
    save("digital_monthly.json", [{"mese": a, "esl_mld": mld(b)} for a, b in q(
        "select m, sum(esl) filter (digital) from g group by m order by m")])

    save("by_ateco.json", [{"ateco": a, "esl_mld": mld(e), "pct": pct(e, 3), "n": k} for a, e, k in q(
        "select div, sum(esl) e, count(*) from g where esl>0 group by 1 order by round(e,2) desc, 1 limit 100")])
    save("by_misura.json", [{"car": a, "titolo": t, "esl_mld": mld(e), "n": k} for a, t, e, k in q(
        "select car, any_value(titolo), sum(esl) e, count(*) from g join c using (car) where esl>0 group by 1 order by round(e,2) desc, 1 limit 400")])
    save("concedenti.json", [{"conc": a, "esl_mld": mld(e), "green_mld": mld(gr),
                              "pct_green": round(100 * (gr or 0) / e, 1)} for a, e, gr in q(
        "select conc, sum(esl) e, sum(esl) filter (green) from g group by 1 order by round(e,2) desc, 1 limit 50")])

    def cat(col):
        tots = q(f"select {col}, sum(esl) e, count(*) filter (esl>0) from r group by 1 order by round(e,2) desc, 1")
        by = q(f"select y, {col}, sum(esl) from r where esl>0 group by 1,2 order by 1,2")
        return [{"bucket": b, "esl_mld": mld(e, 3), "n": k} for b, e, k in tots], nested(by)

    t, by = cat("legal")
    save("legal_base.json", {"totals": t, "by_year": by})
    t, by = cat("instr")
    save("instrument.json", {"totals": t, "by_year": by, "cross": [
        {"legal": a, "instr": b, "esl_mld": mld(e, 3), "n": k} for a, b, e, k in q(
            f"select legal, instr, sum(esl) e, count(*) filter (esl>0) from r where esl>0 group by 1,2 order by round(e,2) desc, 1")]})
    t, by = cat("bucket")
    top = collections.defaultdict(list)
    for b, car, ti, e, k in q("""select * from (select bucket, car, any_value(titolo), sum(esl) e, count(*) from r join c using (car) where esl>0
            group by 1,2) qualify row_number() over (partition by bucket order by round(e,2) desc, car) <= 10 order by round(e,2) desc, 1"""):
        top[b].append({"car": car, "titolo": ti[:90], "esl_mld": mld(e, 3), "n": k})
    save("obiettivi.json", {"totals": t, "by_year": by, "top_misure": {x["bucket"]: top[x["bucket"]] for x in t}})

    # 7 macro-areas, with Terna's two schemes moved from residual to energy
    moved = [CAPACITY_MARKET] if legacy else [CAPACITY_MARKET, MACSE]
    con.execute("create or replace temp table mb (bucket varchar, macro varchar)")
    con.executemany("insert into mb values (?,?)", list(MACRO_OF.items()))
    macro = f"case when car in ({','.join(repr(x) for x in moved)}) then 'Ambiente ed energia' else macro end"
    mt = dict(q(f"select {macro}, sum(esl) from r join mb using (bucket) group by 1"))
    my = nested(q(f"select {macro}, y, sum(esl) from r join mb using (bucket) where esl>0 group by 1,2 order by 1,2"))
    prev = json.loads((old / "obiettivi_macro.json").read_text())["overrides"][0]
    over = []
    for car in moved:
        v = q(f"select y, sum(esl) from g where car='{car}' and esl>0 group by y order by y")
        over.append({**prev, "car": car, "titolo": q(f"select titolo from c where car='{car}'")[0][0],
                     "esl_mld": mld(sum(e for _, e in v)), "by_year": {y: mld(e, 3) for y, e in v}})
        if car == MACSE:
            over[-1]["why"] = "Accumulo elettrico (sicurezza/adeguatezza del sistema), classificato come energia e non come residuo, per coerenza con il mercato della capacità."
    save("obiettivi_macro.json", {"macro": MACRO, "tot": {k: mld(mt[k], 2) for k in MACRO}, "by_year": my,
                                  "overrides": over}, 1)
    save("monthly_macro.json", {m: {k: row.get(k, 0.0) for k in MACRO} for m, row in nested(
        q(f"select m, {macro}, sum(esl) from r join mb using (bucket) group by 1,2 order by 1,2"), 4).items()})
    save("legal_obj.json", {f"{a}|{b}": mld(e, 3) for a, b, e in q(
        f"select legal, {macro} b, sum(esl) e from r join mb using (bucket) group by 1,2 having e >= 5e6 order by round(e,2) desc, 1")})

    # ── sectors
    msec = "coalesce(ms.name,'Altri')"
    con.execute("create or replace temp table ms (l varchar, name varchar)")
    con.executemany("insert into ms values (?,?)", list(MACRO_SECTOR.items()))
    J = "from g left join ms on ms.l = substr(div,1,1) and div <> 'N/D' where esl>0"
    sec = {a: {"esl": mld(e, 3), "crisis": mld(c, 3), "structural": mld(e - (c or 0), 3), "n": k} for a, e, c, k in q(
        f"select {msec}, sum(esl) e, sum(esl) filter (crisis), count(*) {J} group by 1 order by round(e,2) desc, 1")}
    li = {f"{a}|{b}": mld(e) for a, b, e in q("select legal, instr, sum(esl) e from r where esl>0 group by 1,2 order by round(e,2) desc, 1")}
    ins = {f"{a}|{b}": mld(e) for a, b, e in q(
        f"select instr, {msec}, sum(esl) e {J.replace('from g', 'from r')} group by 1,2 order by round(e,2) desc, 1")}
    div30 = {a: mld(e, 3) for a, e in q("select div, sum(esl) e from r where div<>'N/D' group by 1 order by round(e,2) desc, 1 limit 30")}
    so = json.loads((old / "sectors_sankey.json").read_text())
    save("sectors_sankey.json", {"sectors": sec, "ateco_div": div30, "sankey_li": li, "sankey_is": ins,
                                 # hand-made selection, not on the site and not reproducible: left as it was
                                 "ipcei": so["ipcei"], "ipcei_data_max": so.get("ipcei_data_max", "2026-03")})
    LL = {"DE_MINIMIS": "De minimis", "GBER": "GBER", "COVID_TF": "Quadro COVID", "UKRAINE_TF": "Quadro Ucraina",
          "OTHER_NOTIFIED": "Altri notificati", "SIEG": "SIEG"}
    IL = {"GUARANTEE": "Garanzia", "GRANT": "Sovvenzione", "TAX_CREDIT": "Credito d'imposta",
          "RISK_FINANCE": "Finanz. rischio", "LOAN": "Prestito"}
    nodes, idx = [], {}
    for names, col in ((LL.values(), 0), (IL.values(), 1), (sec, 2)):
        for x in names:
            idx[x] = len(nodes)
            nodes.append({"name": x, "col": col})
    links = [{"source": idx[LL[k.split("|")[0]]], "target": idx[IL[k.split("|")[1]]], "value": round(v, 2)} for k, v in li.items() if v >= .3]
    links += [{"source": idx[IL[k.split("|")[0]]], "target": idx[k.split("|")[1]], "value": round(v, 2)} for k, v in ins.items() if v >= .3]
    names = {x["div"]: x["name"] for x in json.loads((old / "sectors_dash.json").read_text())["ateco"]}
    names.update({"J.61": "Telecomunicazioni", "J.62": "Software e consulenza IT", "C.22": "Gomma e plastica",
                  "C.29": "Autoveicoli", "E.38": "Rifiuti e recupero materiali", "C.26": "Elettronica e ottica"})
    omitted = sum(v for d in (li, ins) for v in d.values() if v < .3)
    save("sectors_dash.json", {
        "sect": [{"name": k, "esl": round(v["esl"], 2), "crisis": round(v["crisis"], 2), "struct": round(v["structural"], 2)} for k, v in sec.items()],
        "ateco": [{"div": k, "name": names.get(k, k), "esl": round(v, 2)} for k, v in list(div30.items())[:15]],
        "sankey": {"nodes": nodes, "links": links, "omitted_mld": round(omitted, 2)}})

    # ── regions (single-region grants; BZ + TN = TAA in concentration indices)
    con.execute("create or replace temp table rg (regione varchar, rid varchar, r20 varchar)")
    con.executemany("insert into rg values (?,?,?)", [(a, b, REG20[b]) for a, b in REG.items()])
    yr = nested(q("select y, rid, sum(esl) from g join rg using (regione) group by 1,2 order by 1,2"))
    allr = {a: mld(e, 3) for a, e in q("select r20, sum(esl) e from g join rg using (regione) group by 1 order by round(e,2) desc, 1")}
    greg = [{"regione": a, "green_mld": mld(e, 3)} for a, e in q(
        "select regione, sum(esl) filter (green) e from g join rg using (regione) group by 1 order by round(e,2) desc, 1")]
    save("region_year.json", {"by_year": yr, "all": allr, "green": greg})
    conc = lambda w, key: q(f"""with f as (select {key} r20, cf, sum(esl) e from g join rg using (regione) where esl>0 {w} group by all),
        s as (select *, e / sum(e) over (partition by r20) p from f) select r20, 1e4*sum(p*p), 100*max(p), sum(e) from s group by all order by 1""")
    byy = {}
    for k, h, t1, e in conc("", "y||'|'||r20"):
        y, rid = k.split("|")
        byy.setdefault(y, {})[rid] = {"hhi": round(h, 1), "top1": round(t1, 1), "esl": mld(e, 3)}
    save("region_conc_year.json", {"all": {a: {"hhi": round(h, 1), "top1": round(t1, 1)} for a, h, t1, _ in conc("", "r20")},
                                   "by_year": dict(sorted(byy.items()))})

    # ── beneficiaries
    con.execute("""create or replace table f as select cf, round(sum(esl),2) esl, count(*) nall, count(*) filter (esl>0) n,
        arg_max(denom,(m,d,gk)) denom, arg_max(regione,(m,d,gk)) regione, arg_max(div,(m,d,gk)) div,
        sum(esl) filter (green) gb, sum(esl) filter (strict) gs, sum(esl) filter (digital) dg from g group by cf""")
    if firms_csv:
        con.execute(f"""copy (select cf0 as codice_fiscale, arg_max(denom0,(m,d,gk)) as denominazione, round(sum(esl),2) as esl_eur,
            count(*) as n_concessioni, arg_max(regione,(m,d,gk)) as regione, arg_max(div,(m,d,gk)) as ateco
            from g group by cf0 order by esl_eur desc, cf0) to '{firms_csv}' (header, delimiter ',')""")
    save("beneficiari_top.json", [
        {"key": a, "denom": b, "cf": a, "esl_mld": mld(e), "regione": c, "ateco": d, "green_b": mld(x), "green_s": mld(y_), "digital": mld(z)}
        for a, b, e, c, d, x, y_, z in q(f"select cf, denom, esl, regione, div, gb, gs, dg from f where cf not in {ANOMALIES} order by esl desc, cf limit 5000")])
    region_old = {x["cf"] for x in json.loads((old / "soe.json").read_text())["top_bene"]}
    save("region_top_firm.json", [
        {"regione": a, "cf": b, "denom": c, "esl_mld": mld(e), "reg_tot_mld": mld(t_), "share": round(100 * e / t_, 1), "soe": b in region_old}
        for a, b, c, e, t_ in q("""with x as (select regione, cf, arg_max(denom,(m,d,gk)) dn, sum(esl) e from g where esl>0 group by 1,2)
            select regione, cf, dn, e, sum(e) over (partition by regione) t from x qualify row_number() over (partition by regione order by round(e,2) desc, cf)=1
            order by round(t,2) desc, regione""")])
    t30 = q(f"select sum(esl) from (select esl from f where cf not in {ANOMALIES} order by esl desc limit 30)")[0][0]
    ng30, ngt = q(f"""select sum(esl) filter (cf in (select cf from f where cf not in {ANOMALIES} order by esl desc limit 30)), sum(esl)
        from r where instr<>'GUARANTEE'""")[0]
    dig = [{"denom": a, "cf": b, "esl_mld": mld(e)} for a, b, e in q(f"select denom, cf, dg from f where dg>0 and cf not in {ANOMALIES} order by round(dg,2) desc, 1 limit 25")]
    grb = [{"denom": a, "cf": b, "esl_mld": mld(e)} for a, b, e in q(f"select denom, cf, gb from f where gb>0 and cf not in {ANOMALIES} order by round(gb,2) desc, 1 limit 25")]
    save("rankings.json", {"top30_pct": pct(t30), "top30_pct_no_guarantee": round(100 * ng30 / ngt, 2), "green": grb, "digital": dig}, 1)

    # ── SACE and IPCEI extracts (same schema as before)
    def extract(where, regola=False):
        w = f"from g join c using (car) where esl>0 and {where}"
        e, k, b, gr = q(f"select sum(esl), count(*), count(distinct cf), sum(esl) filter (green) {w}")[0]
        res = {"totals": {"esl_mld": mld(e, 3), "n_grants": k, "n_bene": b, "esl_green_mld": mld(gr, 3), "pct_green": round(100 * (gr or 0) / e, 2)},
               "top_bene": [{"cf": a, "denom": c, "esl_mld": mld(x), "n": n_, "regione": rr, "ateco": dd} for a, c, x, n_, rr, dd in q(
                   f"select cf, arg_max(denom,(m,d,gk)), sum(esl) x, count(*), arg_max(regione,(m,d,gk)), arg_max(div,(m,d,gk)) {w} group by cf order by round(x,2) desc, 1 limit 30")],
               "by_misura": [{"car": a, "titolo": t_, "concedente": c, "esl_mld": mld(x), "n": n_} for a, t_, c, x, n_ in q(
                   f"select car, any_value(titolo), arg_max(conc,d), sum(esl) x, count(*) {w} group by car order by round(x,2) desc, 1 limit 30")],
               "by_year": {y: mld(x) for y, x in q(f"select y, sum(esl) {w} group by y order by y")},
               "by_regione": [{"regione": a, "esl_mld": mld(x), "n": n_} for a, x, n_ in q(f"select regione, sum(esl) x, count(*) {w} group by 1 order by round(x,2) desc, 1 limit 20")],
               "by_ateco": [{"ateco": a, "esl_mld": mld(x), "n": n_} for a, x, n_ in q(f"select div, sum(esl) x, count(*) {w} group by 1 order by round(x,2) desc, 1 limit 15")]}
        return res
    save("sace.json", extract("conc='SACE SpA'"), 1)
    ip = "ipcei"
    res = extract(ip)
    res["by_concedente"] = [{"conc": a, "esl_mld": mld(x), "n": k} for a, x, k in q(f"select conc, sum(esl) x, count(*) from g where esl>0 and {ip} group by 1 order by round(x,2) desc, 1")]
    res["by_regolamento"] = [{"regola": a, "esl_mld": mld(x), "n": k} for a, x, k in q(
        f"select des_reg, sum(esl) x, count(*) filter (esl>0) from r where esl>0 and ipcei group by 1 order by round(x,2) desc, 1")]
    res["top_grants"] = [dict(zip(("denom", "cf", "esl_mld", "data", "regione", "titolo", "concedente"), (a, b, mld(x), *rest))) for a, b, x, *rest in q(
        f"select denom, cf, esl, d::varchar, regione, titolo, conc from g join c using (car) where {ip} order by esl desc, cf limit 20")]
    save("ipcei.json", res, 1)

    # ── state-owned enterprises: fixed perimeter (soe.json), refreshed amounts.
    # The perimeter is the MEF table plus seven companies it does not list: six second-tier
    # subsidiaries and TIM, held by Poste (owners and sources: `note` in soe_graph.json). Firms are linked by tax code:
    # the original matching by name had picked 16 namesakes and missed 47 companies
    S = json.loads((old / "soe.json").read_text())
    per = {x["cf"]: x for x in S["top_bene"]}
    con.execute("create or replace temp table sp (cf varchar, tram varchar)")
    con.executemany("insert into sp values (?,?)", [(a, x["tramite"]) for a, x in per.items()])
    con.execute("create or replace temp table sg as select g.*, tram from g join sp using (cf)")
    # region and sector stay as curated: for a project grant the register can give
    # the project's region, not the registered office (Snam, August 2026)
    for a, e, k in q("select cf, sum(esl), count(*) from sg group by cf"):
        per[a].update(esl_mld=mld(e), n=k)
        per[a]["_e"] = e
    bene = sorted(per.values(), key=lambda x: -x["_e"])
    et = sum(x["_e"] for x in bene)
    trams = [x["tramite"] for x in S["by_tramite"]]
    byt = {t_: [x for x in bene if x["tramite"] == t_] for t_ in trams}
    cdp = sum(x["_e"] for t_ in ("Gruppo CDP", "Mista (MEF + CDP)") for x in byt[t_])
    geo = collections.defaultdict(list)
    for x in bene:
        geo[x["regione"]].append(x)
    tbl = [{k: v for k, v in x.items() if k != "_e"} for x in bene]
    save("soe.json", {
        "totals": {**S["totals"], **{f"n_lvl{i}": sum(x["level"] == r_ for x in bene) for i, r_ in enumerate(("I", "II", "III"), 1)},
                   "n_soe": len(bene), "esl_mld": mld(et, 3), "n_grants": sum(x["n"] for x in bene), "pct_rna": pct(et), "cdp_esl": mld(cdp, 3)},
        "by_tramite": [{"tramite": t_, "esl_mld": mld(sum(x["_e"] for x in v), 3), "n_firms": len(v), "n_grants": sum(x["n"] for x in v)} for t_, v in byt.items()],
        "top_bene": tbl,
        "by_regione": sorted([{"regione": a, "esl_mld": mld(sum(x["_e"] for x in v), 3), "n_firms": len(v), "n_grants": sum(x["n"] for x in v), "top": v[0]["denom"]}
                              for a, v in geo.items()], key=lambda x: -x["esl_mld"])})
    z = lambda rows, keys: {y: {k: {(a, b): mld(v) for a, b, v in rows}.get((y, k), 0.0) for k in keys} for y in years}
    save("soe_yearly.json", {"years": years, "buckets": trams, "by_year": z(q("select y, tram, sum(esl) from sg group by 1,2"), trams),
                             "n_by_year": dict(q("select y, count(*) from sg group by y order by y"))})
    # counts of the SOE section include the few grants with ESL = 0
    top8 = [x["cf"] for x in bene[:8]]
    lab = {"00811720580": "ENEL", "09320630966": "Open Fiber", "09291380153": "STMicroelectronics", "00397130584": "Fincantieri",
           "13271390158": "Snam", "00825790157": "Saipem", "97103880585": "Poste Italiane", "10354890963": "Acciaierie d'Italia",
           "00484960588": "ENI", "00488410010": "TIM"}
    od = json.loads((old / "soe_dims.json").read_text())
    key8 = {lab[c_]: k for c_ in lab for k, cl in zip(od["firm"]["firms"], od["firm"]["firms_clean"]) if cl == lab[c_]}
    clean = [lab.get(c_, per[c_]["denom"]) for c_ in top8]
    keys = [key8.get(x, x) for x in clean]
    fy = {(y, c_): v for y, c_, v in q("select y, cf, sum(esl) from sg group by 1,2")}
    rs = "from r join sp using (cf) where esl>0"
    LG, IN = ["UKRAINE_TF", "COVID_TF", "GBER", "DE_MINIMIS", "SIEG", "OTHER_NOTIFIED"], ["GUARANTEE", "GRANT", "TAX_CREDIT", "RISK_FINANCE", "LOAN"]
    save("soe_dims.json", {
        "firm": {"years": years, "firms": keys, "by_year": {y: {k: mld(fy.get((y, c_))) for k, c_ in zip(keys, top8)} for y in years},
                 "other_by_year": {y: mld(sum(v for (yy, c_), v in fy.items() if yy == y and c_ not in top8)) for y in years}, "firms_clean": clean},
        "legal": {"years": years, "by_year": z(q(f"select y, legal, sum(esl) {rs} group by 1,2"), LG)},
        "instr": {"years": years, "by_year": z(q(f"select y, instr, sum(esl) {rs} group by 1,2"), IN)}})
    fi = collections.defaultdict(lambda: collections.defaultdict(dict))
    IL["TAX_CREDIT"] = "Credito d'imposta"
    for c_, y, i, v in q(f"select cf, y, instr, sum(esl) {rs} group by 1,2,3 order by 1,2,3"):
        if c_ in top8:
            fi[clean[top8.index(c_)]][y][IL[i]] = mld(v)
    save("soe_firm_instr.json", {k: fi[k] for k in clean})
    G = json.loads((old / "soe_graph.json").read_text())
    for x in G["nodes"]:
        if x.get("cf") in per:
            p = per[x["cf"]]
            x.update(esl=p["esl_mld"], n=p["n"], ateco=p["ateco"])
    save("soe_graph.json", G)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--until", default="9999-12", help="last month to include, YYYY-MM")
    ap.add_argument("--legacy-rules", action="store_true", help="reproduce the original ETL's classification, defects included")
    ap.add_argument("--out", default=str(ROOT / "data" / "generated"))
    ap.add_argument("--old", default=str(ROOT / "data" / "generated"), help="where hand-curated fields are read from")
    ap.add_argument("--firms-csv", default="", help="also write one row per beneficiary here (data/firms_all.csv)")
    ap.add_argument("--db", default=str(STAGE / "work.duckdb"), help="work database")
    ap.add_argument("--reuse", action="store_true", help="skip loading, reuse --db from the previous run with the same options")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    if a.reuse:
        con = duckdb.connect(a.db)
        con.execute(f"set temp_directory='{STAGE}/tmp'; set memory_limit='8GB'")
    else:
        con = load(a.until, a.legacy_rules, a.db)
    print(f"loaded in {time.time()-t0:.0f}s", flush=True)
    build(con, out, pathlib.Path(a.old), a.legacy_rules, a.firms_csv)
    m = json.loads((out / "meta.json").read_text())
    print(f"{m['data_min']} - {m['ultima_concessione']}: {m['totale_concessioni']:,} grants, {m['totale_esl_mld']} mld, "
          f"green {m['esl_green_mld']}, digital {m['esl_digital_mld']} ({time.time()-t0:.0f}s)")
