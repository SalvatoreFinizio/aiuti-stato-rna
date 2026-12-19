#!/usr/bin/env python3
import csv, json, collections, pathlib, re
ROOT = pathlib.Path("/Users/salvatorefinizio/Library/CloudStorage/OneDrive-LondonSchoolofEconomics/aiuti_stato")

# official NACE Rev.2 section letter for a 2-digit division (RNA source letters
# are unreliable — e.g. R&D tagged N.72 instead of M.72 — so derive it here)
def nace_section(div2):
    try: d = int(div2)
    except (TypeError, ValueError): return '?'
    for lo, hi, sec in [(1,3,'A'),(5,9,'B'),(10,33,'C'),(35,35,'D'),(36,39,'E'),
        (41,43,'F'),(45,47,'G'),(49,53,'H'),(55,56,'I'),(58,63,'J'),(64,66,'K'),
        (68,68,'L'),(69,75,'M'),(77,82,'N'),(84,84,'O'),(85,85,'P'),(86,88,'Q'),
        (90,93,'R'),(94,96,'S'),(97,98,'T'),(99,99,'U')]:
        if lo <= d <= hi: return sec
    return '?'

# ---- PATSTAT METRICS (optional; built by scripts/build_patstat_metrics.py) ----
# One row per bvdid: family counts, applications per family (market coverage),
# cleantech flags, co-application with public research. Delete this block, the
# three data/patstat_* files and build_patstat_metrics.py to drop the feature.
PM = {}
with open(ROOT/'data/patstat_firm_metrics.csv') as f:
    for x in csv.DictReader(f):
        PM[x['bvdid']] = {k:int(v) for k,v in x.items() if k!='bvdid'}
PMETA = json.loads((ROOT/'data/patstat_meta.json').read_text())
PYEAR = list(csv.DictReader(open(ROOT/'data/patstat_year_metrics.csv')))

# per-bvdid patent family count (aid firms only)
fam = {b:d['n_fam'] for b,d in PM.items()}

# aggregate firms_bvdid to ONE row per bvdid (dedup the multi-CF rows)
F = {}  # bvdid -> dict
matched = 0.0  # aid of every matched beneficiary, sole proprietors included
csv.field_size_limit(10**7)
with open(ROOT/'data/firms_bvdid.csv') as f:
    for x in csv.DictReader(f):
        b = x['bvdid']
        matched += float(x['esl_eur'] or 0)
        # sole proprietors (16-character fiscal code) are outside this analysis:
        # their patent links rest on the personal name alone (see build_patstat_metrics.py)
        if not b or len(x['codice_fiscale']) == 16: continue
        try: esl=float(x['esl_eur'])
        except: esl=0.0
        d = F.get(b)
        if d is None:
            F[b] = {'esl':esl, 'nm':(x['orbis_name'] or x['denominazione']),
                    'ateco':(x['ateco'] or ''), 'nuts3':x['nuts3'], 'reg':x['regione']}
        else:
            d['esl'] += esl
            if not d['ateco'] and x['ateco']: d['ateco']=x['ateco']
            if not d['nuts3'] and x['nuts3']: d['nuts3']=x['nuts3']

def ateco_div(s):
    s=(s or '').strip()
    if '.' not in s: return None
    sec, rest = s.split('.',1)
    d2 = ''.join(ch for ch in rest if ch.isdigit())[:2]
    return (nace_section(d2)+'.'+d2) if (d2 and sec) else None

tot_esl = sum(d['esl'] for d in F.values())
pat_bvdids = [b for b in F if b in fam]
pat_esl = sum(F[b]['esl'] for b in pat_bvdids)
fam_links = sum(fam[b] for b in pat_bvdids)

# ---- TOP FIRMS ----
def firm_row(b):
    p = PM[b]
    return {"nm":F[b]['nm'][:40], "fam":fam[b], "esl":round(F[b]['esl']/1e6,1),
            "ateco":(ateco_div(F[b]['ateco']) or '—'),
            "prov":(F[b]['nuts3'].split(' - ')[-1] if F[b]['nuts3'] else ''),
            "gr":p['n_green'], "pc":p['n_pubcollab'],
            "sz":round(p['n_appln']/p['n_fam'],1)}

top = sorted(pat_bvdids, key=lambda b: -fam[b])[:25]
top_firms = [firm_row(b) for b in top]

# Two rankings per theme, because they answer different questions and the biggest
# portfolios would otherwise win both: VOLUME (who files the most) and INTENSITY
# (what share of the firm's own portfolio it is). Intensity needs a size floor,
# or firms with 11 families out of 11 top the chart on noise.
GREEN_INT_MIN = 100      # families required to rank a firm on green intensity
COLLAB_INT_MIN = 25      # families required to rank a firm on collaboration intensity
COLLAB_INT_MIN_N = 5     # ...and at least this many co-filed families

green_top = [firm_row(b) for b in
             sorted(pat_bvdids, key=lambda b:-PM[b]['n_green'])[:15]
             if PM[b]['n_green'] > 0]
green_int = [firm_row(b) for b in
             sorted((b for b in pat_bvdids
                     if fam[b] >= GREEN_INT_MIN and PM[b]['n_green'] > 0),
                    key=lambda b:-(PM[b]['n_green']/fam[b]))[:15]]
# A university co-filing with a university is not a collaboration, and ATECO does
# not separate them (Politecnico di Milano sits in M.72 next to private R&D
# firms), so public research bodies are identified by name — the same rule the
# PATSTAT pipeline uses for its own sector assignment — and excluded here.
PUBRES = re.compile(r"UNIVERSIT|POLITECNIC|SCUOLA SUPERIORE|SCUOLA NORMALE|"
                    r"CONSIGLIO NAZIONALE|\bISTITUTO\b|\bC\.?N\.?R\b|\bENEA\b|\bINFN\b|"
                    r"AZIENDA OSPEDAL|POLICLINICO|\bIRCCS\b|OSPEDALE", re.I)
not_pubres = [b for b in pat_bvdids if not PUBRES.search(F[b]['nm'] or '')]
collab_top = [firm_row(b) for b in
              sorted((b for b in not_pubres if fam[b] >= 10),
                     key=lambda b:-PM[b]['n_pubcollab'])[:15]
              if PM[b]['n_pubcollab'] > 0]
collab_int = [firm_row(b) for b in
              sorted((b for b in not_pubres
                      if fam[b] >= COLLAB_INT_MIN
                      and PM[b]['n_pubcollab'] >= COLLAB_INT_MIN_N),
                     key=lambda b:-(PM[b]['n_pubcollab']/fam[b]))[:15]]

# Patents that clearly belong to a namesake or another body (Orbis-PATSTAT correspondence):
# a winery with the car maker's portfolio, small local firms with a multinational's. They stay
# in the firm rankings, flagged on the page, but not in the sector and province totals,
# where a single one can decide the ranking.
WRONG_PATENTS = re.compile(r"^(PIAGGIO S\.R\.L|MEFINA|COGEMA|A\.G\. F\.LLI ROBERTO DI PIERO|SIR S\.P\.A|S\.I\.R\. S\.R\.L|"
                           r"UNIVERSITA' DEGLI STUDI DI BARI|FERRARI F\.LLI LUNELLI|FPT INDUSTRIE|CAMPAGNOLO - S\.R\.L|"
                           r"LEPETIT S\.R\.L|IBSA FARMACEUTICI ITALIA)", re.I)
wrong = {b for b in pat_bvdids if WRONG_PATENTS.match((F[b]['nm'] or '').strip('" '))}
fam_ok = {b:n for b,n in fam.items() if b not in wrong}
links_ok = sum(fam_ok[b] for b in pat_bvdids if b in fam_ok)
print("left out of sector and province totals:", sorted((F[b]['nm'], fam[b], F[b]['nuts3'][-12:]) for b in wrong))

# ---- SECTORS (NACE 2-digit) ----
NACE2 = {
 '01':'Agricoltura','03':'Pesca','05':'Estraz. carbone','06':'Estraz. petrolio/gas','08':'Estraz. minerali',
 '10':'Alimentari','11':'Bevande','13':'Tessile','14':'Abbigliamento','15':'Pelle/calzature','16':'Legno',
 '17':'Carta','18':'Stampa','19':'Coke/raffinazione','20':'Chimica','21':'Farmaceutica','22':'Gomma/plastica',
 '23':'Minerali non metalliferi','24':'Metallurgia','25':'Prodotti in metallo','26':'Elettronica/ottica',
 '27':'App. elettriche','28':'Macchinari','29':'Autoveicoli','30':'Altri mezzi trasporto','31':'Mobili',
 '32':'Altre manifatture','33':'Riparaz./install. macchine','35':'Energia elettrica/gas','36':'Acqua',
 '37':'Reti fognarie','38':'Rifiuti','41':'Costruz. edifici','42':'Ingegneria civile','43':'Costruz. specializzate',
 '45':'Commercio autoveicoli','46':"Commercio all'ingrosso",'47':'Commercio al dettaglio','49':'Trasporto terrestre',
 '50':'Trasporto marittimo','51':'Trasporto aereo','52':'Magazzinaggio/logistica','53':'Poste','55':'Alloggio',
 '56':'Ristorazione','58':'Editoria','59':'Cinema/audiovisivo','60':'Radio/TV','61':'Telecomunicazioni',
 '62':'Software/IT','63':'Servizi informativi','64':'Servizi finanziari','65':'Assicurazioni','68':'Immobiliare',
 '69':'Legale/contabilità','70':'Direzione/consulenza','71':'Architettura/ingegneria','72':'Ricerca e sviluppo',
 '73':'Pubblicità','74':'Altre attività prof.','77':'Noleggio/leasing','78':'Lavoro','79':'Agenzie viaggio',
 '80':'Vigilanza','81':'Servizi edifici','82':'Servizi alle imprese','84':'Pubblica amministrazione',
 '85':'Istruzione','86':'Sanità','87':'Assistenza residenziale','88':'Assistenza sociale','90':'Arte/spettacolo',
 '91':'Biblioteche/musei','93':'Sport/intrattenimento','94':'Associazioni','95':'Riparazioni','96':'Altri servizi',
}
# aggregate by ATECO division number (merge e.g. M.72 / N.72 -> one R&D row)
sec = collections.defaultdict(lambda:[0.0,0,0,0,0])  # div2 -> [esl, fam, nfirms, green, appln]
domsec = collections.defaultdict(lambda: collections.defaultdict(float))  # div2 -> {section: esl}
for b,d in F.items():
    ad = ateco_div(d['ateco'])
    if not ad: continue
    sect_letter, div2 = ad.split('.')
    sec[div2][0]+=d['esl']; sec[div2][2]+=1
    domsec[div2][sect_letter]+=d['esl']
    if b in fam_ok:
        sec[div2][1]+=fam[b]; sec[div2][3]+=PM[b]['n_green']; sec[div2][4]+=PM[b]['n_appln']
sectors=[]
for div2,(e,fa,nf,gr,ap) in sec.items():
    dom = nace_section(div2)
    sectors.append({"code":dom+'.'+div2, "lab":NACE2.get(div2,div2), "esl":round(e/1e9,3), "fam":fa,
                    "as":round(e/tot_esl*100,3), "ps":round(fa/links_ok*100,3),
                    "gr":gr, "gs":round(gr/fa*100,1) if fa else 0.0,
                    "sz":round(ap/fa,1) if fa else 0.0})
sectors=[s for s in sectors if s['as']>=0.3 or s['ps']>=0.3]
sectors.sort(key=lambda s:-(s['as']+s['ps']))

# ---- NUTS3 (provinces) ----
prov = collections.defaultdict(lambda:[0,0,0,0])  # code -> [fam, n_pat_firms, n_aid_firms, green]
name = {}
for b,d in F.items():
    if not d['nuts3']: continue
    code=d['nuts3'].split(' - ')[0].strip(); name[code]=d['nuts3'].split(' - ',1)[-1].strip()
    prov[code][2]+=1
    if b in fam_ok:
        prov[code][0]+=fam[b]; prov[code][1]+=1; prov[code][3]+=PM[b]['n_green']
nuts3={c:{"nm":name[c],"fam":fa,"pf":pf,"nf":nf,"gr":gr}
       for c,(fa,pf,nf,gr) in prov.items() if c not in ('N/D','')}

# ---- PATSTAT METRICS: universe-level stats + the green filing-year series ----
P = PMETA
def pct(n): return round(n/P['n_fam']*100,1)
pat_meta = {
    "n_fam":P['n_fam'], "n_appln":P['n_appln'],
    "avg_size":round(P['n_appln']/P['n_fam'],1),
    "multi":P['multi'], "multi_pct":pct(P['multi']), "size_dist":P['size_dist'],
    "green":P['green'], "green_pct":pct(P['green']), "iea":P['iea'],
    "dirty":P['dirty'], "dirty_pct":pct(P['dirty']),
    "adapt":P['adapt'], "adapt_pct":pct(P['adapt']),
    "coappl":P['coappl'], "coappl_pct":pct(P['coappl']),
    "pubcollab":P['pubcollab'], "pubcollab_pct":pct(P['pubcollab']),
}
# green share by filing year (same family universe, so the shares are internally
# consistent); 1990+ only — earlier cohorts are too thin for a share.
green_year = [{"y":int(r['year']), "fam":int(r['n_fam']), "gr":int(r['n_green']),
               "dy":int(r['n_dirty'])}
              for r in PYEAR if 1990 <= int(r['year']) <= 2024]
# sectors ranked by how green their patenting is (material sectors only)
green_sectors = sorted([s for s in sectors if s['fam'] >= 500],
                       key=lambda s:-s['gs'])[:12]

out={"meta":{"matched_mld":round(matched/1e9,3),"tot_esl_mld":round(tot_esl/1e9,1),"pat_esl_mld":round(pat_esl/1e9,1),
             "pat_esl_pct":round(pat_esl/tot_esl*100,1),"n_pat_firms":len(pat_bvdids),
             "n_firms":len(F),"fam_links":fam_links,"pat":pat_meta},
     "top_firms":top_firms,"sectors":sectors,"nuts3":nuts3,
     "green_year":green_year,"green_top":green_top,"green_int":green_int,
     "green_sectors":green_sectors,"collab_top":collab_top,"collab_int":collab_int}
# filing-year series from the same PATSTAT vintage as green_year (so the two
# time charts on the page agree); previously carried forward from an older run
out["by_year"] = {str(r['year']): int(r['n_fam']) for r in PYEAR
                  if 1990 <= int(r['year']) <= 2024}
# ---- STATE-OWNED FIRMS ----
# Same PATSTAT edition and same Orbis match as the rest. The technology label (top CPC
# subclass) needs the raw CPC table: it is carried over from the July 2026 build
# (build_soe_data.py) and left empty for firms that build had missed.
prev = ROOT/'data/generated/innovation.json'
old_soe = {e["nm"].lower(): e for e in json.loads(prev.read_text()).get("soe", {}).get("entities", [])} if prev.exists() else {}
NICE = {"Stm Holding NV":"STMicroelectronics","SAIPEM":"Saipem","VERSALIS":"Versalis","ANSALDO ENERGIA":"Ansaldo Energia","SNAM":"Snam",
        "AVIO":"Avio","FINCANTIERI":"Fincantieri","ELETTRONICA":"Elettronica","TERNA - RETE ELETTRICA NAZIONALE":"Terna",
        "ENEL GREEN POWER":"Enel Green Power","TELESPAZIO":"Telespazio","LARIMART":"Larimart","ENEL X WAY":"Enel X Way","ENEL X":"Enel X",
        "ANAS":"Anas","ENEL GRIDS":"Enel Grids","CERAMICA DOLOMITE":"Ceramica Dolomite","FSTECHNOLOGY":"FS Technology","Poste italiane":"Poste Italiane",
        "Ferrovie dello Stato Italiane":"Ferrovie dello Stato","G.E.M. ELETTRONICA":"G.E.M. Elettronica","ENI REWIND":"Eni Rewind","REITHERA":"ReiThera",
        "POSTEL":"Postel","ITALGAS":"Italgas","Gse":"GSE","ENEL GLOBAL TRADING":"Enel Global Trading","TEKLA":"Tekla","SICAMB":"Sicamb","POSTEPAY":"PostePay",
        "ORIZZONTE - SISTEMI NAVALI":"Orizzonte Sistemi Navali","MONTE PASCHI FIDUCIARIA":"MPS Fiduciaria","ENIPOWER":"EniPower","ENEL ITALIA":"Enel Italia","AUDITEL":"Auditel"}
GRP = {"STM HOLDING":"STMicroelectronics","LEONARDO":"Leonardo","ENI":"ENI","CDP":"CDP","ENEL":"Enel",
       "FERROVIE DELLO STATO ITALIANE":"Ferrovie dello Stato","POSTE ITALIANE":"Poste","AGENZIA ATTR INVEST INVITALIA":"Invitalia"}
per = {x["cf"]:x for x in json.loads((ROOT/'data/generated/soe.json').read_text())["top_bene"]}
branch = {n["cf"]:n["branch"] for n in json.loads((ROOT/'data/generated/soe_graph.json').read_text())["nodes"] if n.get("cf")}
GROUP = {"05617841001":"00811720580"}   # Enel Produzione counts with Enel, as in build_datamarts.py
ent = {}
with open(ROOT/'data/firms_bvdid.csv') as f:
    for x in csv.DictReader(f):
        cf = GROUP.get(x['codice_fiscale'], x['codice_fiscale'])
        if cf in per and x['bvdid'] in PM:
            p, br = per[cf], branch.get(cf, "")
            nm = NICE.get(p["denom"], p["denom"]); o = old_soe.get(nm.lower(), {})
            e = ent.setdefault(cf, {"nm":nm, "fam":0, "esl":round(p["esl_mld"],3), "grp":GRP.get(br, br.title()),
                                    "cpc":o.get("cpc"), "tech":o.get("tech")})
            e["fam"] += PM[x['bvdid']]['n_fam']
ent = list(ent.values())
ent.sort(key=lambda e:(-e["fam"], e["nm"]))
out["soe"] = {"meta":{"n_entities":len(ent), "n_families":sum(e["fam"] for e in ent)}, "entities":ent,
              "by_year":{r["year"]:int(r["n_fam"]) for r in csv.DictReader(open(ROOT/'data/patstat_soe_year.csv'))}}
prev.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')))

m=out['meta']
print(f"firms(distinct bvdid): {m['n_firms']:,}  patenting: {m['n_pat_firms']:,} ({m['n_pat_firms']/m['n_firms']*100:.1f}%)")
print(f"ESL tot €{m['tot_esl_mld']}B  patenting €{m['pat_esl_mld']}B ({m['pat_esl_pct']}%)  fam-links {m['fam_links']:,}")
print(f"sectors kept: {len(sectors)}  provinces: {len(nuts3)}  by_year preserved: {'yes' if out.get('by_year') else 'no'}")
p=pat_meta
print(f"PATSTAT: {p['n_fam']:,} famiglie distinte · {p['n_appln']:,} domande "
      f"(media {p['avg_size']}/famiglia, {p['multi_pct']}% multi-giurisdizione)")
print(f"  verdi {p['green']:,} ({p['green_pct']}%) di cui IEA {p['iea']:,} · "
      f"fossili {p['dirty']:,} ({p['dirty_pct']}%) · adattamento {p['adapt']:,}")
print(f"  co-depositate {p['coappl_pct']}% · con ricerca pubblica {p['pubcollab_pct']}%")
print("TOP green firms:")
for t in green_top[:8]: print(f"  {t['gr']:>4} verdi / {t['fam']:>5} fam  {t['nm'][:34]:<34} {t['ateco']}")
print("TOP firms (deduped):")
for t in top_firms[:12]: print(f"  {t['fam']:>5}  €{t['esl']:>7.1f}M  {t['nm'][:30]:<30} {t['ateco']:<6}  {t['prov']}")
print("TOP sectors by patent share:")
for s in sorted(sectors,key=lambda s:-s['ps'])[:10]: print(f"  {s['code']:<6} {s['lab'][:22]:<22} aid {s['as']:>5.1f}%  pat {s['ps']:>5.1f}%  scarto {s['ps']-s['as']:+5.1f}  €{s['esl']}B")
