"""Everything the pages say with a number, read from data/generated/*.json.
Nothing here is typed in by hand except the constants at the top."""
import calendar
import json
from types import SimpleNamespace as NS

from .names import nice

# ── FIGURES TYPED BY HAND ────────────────────────────────────────────────────
# They come from the raw register files or from outside sources, not from data/generated, so new data do not update them.
# When the data change the build stops. Then: redo the figures below and those at the top of pages/geografia.py, controllate.py,
# green.py and innovazione.py, reread the sentences that use them, and write here the date of the last award.
CHECKED_WITH = "2026-12-02"
# nominal GDP, € bn: Eurostat nama_10_gdp, update of 26 June 2026. A finished year needs its own figure, or a place in GDP_PENDING
# until Eurostat publishes it (usually in March). GDP_SOURCE is printed on the pages: change it with the figures.
GDP = {"2016": 1704.9, "2017": 1744.5, "2018": 1777.7, "2019": 1804.1, "2020": 1670.0, "2021": 1842.5,
       "2022": 1998.1, "2023": 2142.7, "2024": 2202.0, "2025": 2258.0}
GDP_SOURCE, GDP_PENDING = ("giugno 2026", "June 2026"), ()
# residents on 1 January 2025, millions: ISTAT, through Eurostat table demo_r_d2jan (update of 10 December 2026)
POP = {"PIE": 4.251868, "VDA": 0.122532, "LIG": 1.510143, "LOM": 10.033918, "TAA": 1.086252, "VEN": 4.853472, "FVG": 1.193284, "EMR": 4.461998, "TOS": 3.657716,
       "UMB": 0.851473, "MAR": 1.480545, "LAZ": 5.709178, "ABR": 1.269118, "MOL": 0.287814, "CAM": 5.582337, "PUG": 3.877395, "BAS": 0.530004, "CAL": 1.834646,
       "SIC": 4.787390, "SAR": 1.562381}
REG = {"LOM": "Lombardia", "LAZ": "Lazio", "VEN": "Veneto", "CAM": "Campania", "EMR": "Emilia-Romagna", "PIE": "Piemonte", "PUG": "Puglia",
       "TOS": "Toscana", "SIC": "Sicilia", "FVG": "Friuli-Venezia Giulia", "MAR": "Marche", "TAA": "Trentino-Alto Adige", "ABR": "Abruzzo",
       "SAR": "Sardegna", "LIG": "Liguria", "CAL": "Calabria", "UMB": "Umbria", "BAS": "Basilicata", "MOL": "Molise", "VDA": "Valle d’Aosta"}
REG_EN = {"LOM": "Lombardy", "EMR": "Emilia-Romagna", "PIE": "Piedmont", "PUG": "Apulia", "TOS": "Tuscany", "SIC": "Sicily",
          "TAA": "Trentino-Alto Adige", "SAR": "Sardinia", "VDA": "Aosta Valley"}
MONTHS = ("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(),
          "January February March April May June July August September October November December".split())
BIOMETHANE, CAPACITY = "24991", "12527"           # register codes (CAR): Recovery Plan biomethane, capacity market
# Biomethane awards dated 2026: € bn and number (no datamart has a scheme by year).
BIO_YEAR, BIO_IN_YEAR, BIO_AWARDS = "2026", 37.634, 494
# Guarantees: under the COVID and Ukraine frameworks the register's aid element equals the guaranteed amount (282.2 of
# 282.5 bn). In all the others it is 13.4 of 183.0 bn, in %:
OTHER_GUARANTEES = 7
# Filed as tax measures but granted by INPS (relief on social contributions, 24.2) and CSEA (energy bills, 14.6), € bn.
INPS_CSEA = 38.8
# December 2020: SME Guarantee Fund (CAR 12627, 15884, 16615, 18730) awards dated 10 (10.4), 20 (27.0) or 31 December (13.7), € bn.
SAME_DAYS = 51.0
# Objective "Protezione ambientale", € bn. Three quarters is relief to energy-intensive firms (CAR 2172 and 33108, 14.5).
ENV_PROTECTION = 19.2
# Part of the GBER aid recorded under its predecessor, Reg. (EC) 800/2008, and "TF Crisi Medio Oriente", C(2026) 2593, € bn.
OLD_GBER, MIDDLE_EAST = 4.9, 0.5
# The two amounts that are most likely data-entry errors, € bn: BAR.MA snc (CAR 19754, November 2025) and Vercelli srl (CAR 9587, April 2021).
BARMA, VERCELLI = 2.408, 3.049
# Awards in the files with an aid element of zero: not counted anywhere on the site.
ZERO_AWARDS = 365394


def month(m, en=False):
    """2026-11 -> novembre 2026, November 2026."""
    return f"{MONTHS[en][int(m[5:7]) - 1]} {m[:4]}"


def at(m, en=False):
    """a dicembre 2020, ad agosto 2022; in December 2020."""
    s = month(m, en)
    return f"in {s}" if en else f"{'ad' if s[0] in 'ao' else 'a'} {s}"


CITY_EN = {"Milano": "Milan", "Roma": "Rome", "Torino": "Turin", "Napoli": "Naples", "Firenze": "Florence", "Venezia": "Venice", "Genova": "Genoa", "Padova": "Padua", "Mantova": "Mantua", "Siracusa": "Syracuse",
           "Monza e Brianza": "Monza and Brianza", "Massa-Carrara": "Massa and Carrara", "Pesaro e Urbino": "Pesaro and Urbino", "Reggio nell’Emilia": "Reggio Emilia", "Reggio di Calabria": "Reggio Calabria", "Forlì-Cesena": "Forlì and Cesena"}


def province(raw, en=False):
    """Clean name of a province. A few were saved with the wrong encoding ("ForlÃ¬"): undo it."""
    try:
        raw = raw.encode("cp1252").decode("utf-8")
    except UnicodeError:
        pass
    s = {"Monza e della Brianza": "Monza e Brianza", "Valle D'Aosta": "Valle d’Aosta"}.get(raw, raw).replace("'", "’")
    return {**CITY_EN, "Valle d’Aosta": "Aosta Valley"}.get(s, s) if en else s


def region(raw, en=False):
    """One spelling for a region, whichever file it comes from:
    "Valle d'Aosta/Vallée d'Aoste" becomes Valle d’Aosta, or Aosta Valley in English."""
    name = (raw or "").split("/")[0].replace("'", "’")
    if not en:
        return name
    return {REG[k]: v for k, v in REG_EN.items()}.get(name, name.replace("Provincia Autonoma di", "Province of"))


def load(folder):
    J = lambda f: json.loads((folder / f).read_text(encoding="utf-8"))
    D = NS(J=J, GDP=GDP, POP=POP, REG=REG, REG_EN=REG_EN)
    D.meta = J("meta.json")
    y, m, d = D.meta["ultima_concessione"].split("-")
    day = int(d)
    whole = day == calendar.monthrange(int(y), int(m))[1]                           # the last month is complete
    D.LAST, D.PARTIAL = y, None if whole and m == "12" else y                       # last year in the data, and the same if it is still incomplete
    D.last = (("all’" if day in (8, 11) else "al\u00a0") + f"{'1°' if day == 1 else day}\u00a0{MONTHS[0][int(m) - 1]}",   # al 2 dicembre
              f"{day}\u00a0{MONTHS[1][int(m) - 1]}")                                                                  # 2 December
    D.tot, D.n = D.meta["totale_esl_mld"], D.meta["totale_concessioni"]
    D.yearly = J("yearly.json")
    D.years = sorted(D.yearly)
    D.no_gdp, D.gdp_source = [x for x in D.years if x not in GDP], GDP_SOURCE
    m = J("obiettivi_macro.json")
    D.macro, D.macro_year, D.overrides = m["tot"], m["by_year"], {o["car"]: o for o in m["overrides"]}
    D.crisis, D.energy = D.macro["Risposta alle crisi"], D.macro["Ambiente ed energia"]
    D.monthly = J("monthly_macro.json")
    D.misure = {r["car"]: r for r in J("by_misura.json")}

    def scheme(car, what):
        if car not in D.misure:
            raise SystemExit(f"by_misura.json no longer has CAR {car}, {what}: the pages name it")
        return D.misure[car]["esl_mld"]
    D.scheme = scheme
    D.bio, D.bio_year, D.bio_in_year, D.bio_awards = scheme(BIOMETHANE, "Recovery Plan biomethane"), BIO_YEAR, BIO_IN_YEAR, BIO_AWARDS
    D.capacity = scheme(CAPACITY, "the capacity market")
    D.same_days, D.env_protection, D.old_gber, D.middle_east, D.zero_awards, D.barma, D.vercelli = SAME_DAYS, ENV_PROTECTION, OLD_GBER, MIDDLE_EAST, ZERO_AWARDS, BARMA, VERCELLI
    i, l = J("instrument.json"), J("legal_base.json")
    D.instr, D.instr_year = {r["bucket"]: r["esl_mld"] for r in i["totals"]}, i["by_year"]
    D.instr_n = {r["bucket"]: r["n"] for r in i["totals"]}
    D.legal, D.legal_year = {r["bucket"]: r["esl_mld"] for r in l["totals"]}, l["by_year"]
    D.legal_n = {r["bucket"]: r["n"] for r in l["totals"]}
    s = J("sectors_dash.json")
    D.sect, D.ateco, D.sankey = {r["name"]: r for r in s["sect"]}, s["ateco"], s["sankey"]
    node = D.sankey["nodes"]
    D.crisis_guarantees = sum(k["value"] for k in D.sankey["links"] if node[k["source"]]["name"] in ("Quadro COVID", "Quadro Ucraina") and node[k["target"]]["name"] == "Garanzia")
    D.other_guarantees, D.inps_csea = OTHER_GUARANTEES, INPS_CSEA
    D.ateco_exact = J("sectors_sankey.json")["ateco_div"]                    # three decimals: rounding the two of sectors_dash again can be off by one
    for r in D.ateco:
        r["esl"] = D.ateco_exact[r["div"]]
    D.legal_obj = J("legal_obj.json")
    plain = {k: v for k, v in D.legal_obj.items() if k.split("|")[0] not in ("COVID_TF", "UKRAINE_TF") and k.split("|")[1] not in ("Ambiente ed energia", "Risposta alle crisi")}
    D.small_rules = sum(v for k, v in plain.items() if k.split("|")[0] in ("GBER", "DE_MINIMIS")) / sum(plain.values()) * 100      # weight of GBER and de minimis outside crises and energy
    D.rankings = J("rankings.json")
    soe = J("soe.json")
    D.soe, D.soe_list, D.soe_chain, D.soe_reg = soe["totals"], soe["top_bene"], soe["by_tramite"], soe["by_regione"]
    D.soe_year, D.soe_dims, D.soe_firm = J("soe_yearly.json"), J("soe_dims.json"), J("soe_firm_instr.json")
    # BvD identifiers are licensed: only these fields ever leave this function
    D.top = [NS(name=nice(r["denom"], r["cf"]), cf=r["cf"], v=r["esl_mld"], reg=r["regione"], ateco=r["ateco"]) for r in J("beneficiari_top.json")[:60]]
    public = {r["cf"] for r in D.soe_list}
    for r in D.top:
        r.public = r.cf in public
    D.unmatched_big = sum(r["esl_mld"] > .1 and not r["bvdid"] for r in J("beneficiari_top.json"))        # a count: the identifiers stay here
    D.inn = J("innovation.json")
    D.conc = J("concedenti.json")
    D.green_m, D.digital_m = J("green_monthly.json"), J("digital_monthly.json")
    D.region = J("region_year.json")
    D.region_conc = J("region_conc_year.json")
    D.nuts3, D.nuts_meta = J("by_nuts3.json"), J("nuts_meta.json")
    sace = J("sace.json")
    D.sace, D.sace_to = sace["totals"], {r["cf"]: r["esl_mld"] for r in sace["top_bene"]}
    D.graph = J("soe_graph.json")
    D.all_months = sorted(D.monthly)
    D.months = [k for k in D.all_months if whole or k < D.meta["data_max"]]  # for the charts: without a last month that is cut short
    D.span = (f"da {month(D.months[0])} a {month(D.months[-1])}", f"{month(D.months[0], True)} to {month(D.months[-1], True)}")
    tail = month(D.meta["data_max"]), month(D.meta["data_max"], True)
    D.cut = ("", "") if whole else (f"{tail[0].capitalize()}, fermo al giorno {day}, è nella tabella dei dati ma non nel grafico.",
                                    f"{tail[1]}, which stops at day {day}, is in the data table but not in the chart.")
    D.sum_years = lambda by, key, ys: [round(by.get(y, {}).get(key, 0), 4) for y in ys]
    return D


def check(D):
    """Two lists of problems: files that disagree with each other, and figures typed by hand that the data have left behind."""
    out, typed = [], []
    ok = lambda name, a, b, tol=0.06: out.append((abs(a - b) <= tol, f"{name}: {a:.3f} vs {b:.3f}"))
    if D.meta["ultima_concessione"] != CHECKED_WITH:
        typed.append(f"the data now end on {D.meta['ultima_concessione']}, these figures were checked with data up to {CHECKED_WITH}: follow the note at the top of scripts/sitegen/data.py")
    typed += [f"{y} is over and has no GDP: add it to GDP and update GDP_SOURCE in scripts/sitegen/data.py, or add the year to GDP_PENDING if Eurostat has not published it yet" for y in D.no_gdp if y != D.PARTIAL and y not in GDP_PENDING]
    ok("yearly vs meta", sum(y["esl"] for y in D.yearly.values()), D.tot)
    ok("macro vs meta", sum(D.macro.values()), D.tot)
    ok("instruments vs meta", sum(D.instr.values()), D.tot)
    ok("legal bases vs meta", sum(D.legal.values()), D.tot)
    ok("sectors vs meta", sum(r["esl"] for r in D.sect.values()), D.tot)
    ok("ATECO divisions vs meta (by_ateco)", sum(r["esl_mld"] for r in D.J("by_ateco.json")), D.tot)
    ok("sectors vs meta (sectors_sankey)", sum(v["esl"] for v in D.J("sectors_sankey.json")["sectors"].values()), D.tot)
    ok("legal bases by objective vs meta", sum(D.legal_obj.values()), D.tot)
    ok("monthly vs meta", sum(sum(v.values()) for v in D.monthly.values()), D.tot)
    ok("green monthly vs meta", sum(r["broad_mld"] or 0 for r in D.green_m), D.meta["esl_green_mld"])
    ok("digital monthly vs meta", sum(r["esl_mld"] or 0 for r in D.digital_m), D.meta["esl_digital_mld"])
    for k, v in D.macro.items():
        ok(f"macro by year: {k}", sum(D.macro_year[k].values()), v)
    both = lambda x, k: x.get(k, 0) + (x.get("BZ", 0) + x.get("TN", 0) if k == "TAA" else 0)          # Bolzano and Trento are apart in the yearly figures
    for k, v in D.region["all"].items():
        ok(f"region by year: {k}", sum(both(x, k) for x in D.region["by_year"].values()), v)
    ok("state holdings, list vs total", sum(r["esl_mld"] for r in D.soe_list), D.soe["esl_mld"])
    ok("state holdings, chains vs total", sum(r["esl_mld"] for r in D.soe_chain), D.soe["esl_mld"])
    ok("state holdings, graph vs total", sum(n["esl"] for n in D.graph["nodes"] if n["kind"] == "societa"), D.soe["esl_mld"])
    ok("state holdings, years vs total", sum(sum(v.values()) for v in D.soe_year["by_year"].values()), D.soe["esl_mld"])
    for k in ("legal", "instr"):
        ok(f"state holdings, {k} vs total", sum(sum(v.values()) for v in D.soe_dims[k]["by_year"].values()), D.soe["esl_mld"])
    # files written by the later steps (Orbis, PATSTAT): a forgotten step would mix two vintages
    ok("nuts_meta vs meta", D.nuts_meta["esl_total_mld"], D.tot)
    ok("provinces vs matched aid", sum(r["esl_mld"] for r in D.nuts3), D.nuts_meta["esl_matched_mld"])
    top = {r["cf"]: r for r in D.J("beneficiari_top.json")}
    for k, field in (("green", "green_b"), ("digital", "digital")):
        ok(f"rankings vs beneficiaries, {k}", sum(r["esl_mld"] for r in D.rankings[k][:15]), sum(top.get(r["cf"], {}).get(field) or 0 for r in D.rankings[k][:15]))
    if "matched_mld" in D.inn["meta"]:                                       # tells whether build_innovation_data.py was run again
        ok("innovation vs matched aid", D.inn["meta"]["matched_mld"], D.nuts_meta["esl_matched_mld"])
    aid = {r.name: r.v for r in D.top}
    for r in D.inn["top_firms"][:20]:
        if nice(r["nm"]) in aid:
            ok(f"innovation vs beneficiaries, {nice(r['nm'])}", r["esl"] / 1000, aid[nice(r["nm"])])
    return [m for fine, m in out if not fine], typed
