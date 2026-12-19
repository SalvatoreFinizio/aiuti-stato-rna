"""State holdings: which companies receive aid, through which chain of ownership, when, under which rules, where."""
import math

from ..data import region
from ..engine import claim, esc, word
from ..names import english, nice, WITH
from ..terms import CHAIN, CHAIN_C, CRISIS, INSTR, INSTR_C, LEGAL, LEGAL_C, pick, via

# Facts that no data file carries.
# TIM: the share of ordinary shares held by Poste after its offer, %, 30 September 2026 (gruppotim.it, shareholders), and by CDP in 2022, sold to Poste in February 2025
TIM, TIM_NOW, TIM_2022 = "00488410010", 86.95, 9.8
ENEL_DATE = ("20 aprile", "20 April")                    # 2023. Raw register, award COR 12486348: SupportItalia (CAR 24682), granted by SACE
# Also checked in the raw register: of Enel's aid other than that guarantee, 6.06 bn, 99.4% is capacity market (CAR 12527) and MACSE (CAR 35957).
# Companies of the list that the MEF table does not list (scripts/build_datamarts.py): subsidiaries of subsidiaries, and TIM. Enel Produzione is the seventh.
ADDED = {"TIM", "Enel Green Power Italia", "Enel X Way Italia", "Eni Plenitude Storage Italy", "Eni Storage Systems", "Mercitalia Intermodal"}

# soe_firm_instr.json names its firms; these are the same names and tax codes as in build_datamarts.py.
DETAIL_CF = {"ENEL": "00811720580", "Open Fiber": "09320630966", "STMicroelectronics": "09291380153", "Fincantieri": "00397130584",
             "Snam": "13271390158", "Saipem": "00825790157", "Poste Italiane": "97103880585", "Acciaierie d'Italia": "10354890963", "ENI": "00484960588", "TIM": "00488410010"}
# Granting bodies that are on the MEF's list, as concedenti.json spells them, the largest first; and the schemes of the SME Guarantee Fund (CAR)
GRANTORS = ("MedioCredito Centrale SpA", "SACE SpA", "GSE — Gestore Servizi Energetici SpA", "Invitalia SpA", "Terna SpA", "Infratel Italia SpA", "SIMEST", "Acquirente Unico SpA")
SME_FUND = ("12627", "15884", "16615", "18730", "28040", "526", "16617", "27308")
TOP, SHOWN = 15, 25                                      # firms in the drill-down, rows of the full list before "show all"
MIN_YEAR = 0.05                                          # € bn: below this the split of a year means nothing
MIN_GDP = 0.05                                           # %: smaller shares are not written on the chart
TO = {                                                   # the chains inside a sentence: the largest share goes to…
    "Diretta MEF": ("alle partecipate dirette del MEF", "direct MEF holdings"), "Grandi gruppi (capofila)": ("alle partecipate dei grandi gruppi", "companies held by the large groups"),
    "Gruppo CDP": ("al gruppo CDP", "the CDP group"), "Mista (MEF + CDP)": ("a Eni e Poste", "Eni and Poste"), "Altri Ministeri": ("alle società degli altri ministeri", "companies of other ministries"),
}


def figures(D, L, B):
    t, en = L.t, L.en
    red, ink = "var(--red)", "var(--s1)"
    bn = t("mld €", "€bn")
    firms, total, years = D.soe_list, D.soe["esl_mld"], D.soe_year["years"]
    by_cf = {r["cf"]: r for r in firms}
    def name(r):
        return english(nice(r["denom"], r["cf"]), en)

    def label(r):                                        # in figures: says that Enel includes Enel Produzione
        return name(r) + WITH.get(r["cf"], ("", ""))[en]

    def based(r):                                        # "nel Lazio", "in Lombardia"
        return t({"Lazio": "nel Lazio", "Marche": "nelle Marche"}.get(r, "in " + r), "in " + region(r, en))

    def stake(r):
        return t("n.d.", "n/a") if r["quota"] == "n.d." else r["quota"].replace(",", ".") if en else r["quota"]

    def join(xs):
        return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + t(" e ", " and ") + xs[-1]

    def count(n):                                        # eight, otto
        return word(n, L.code)

    def the(prep, x, d=0):
        """Italian article or preposition before a percentage: il 36%, l’86%, allo 0,3%."""
        s = L.pct(x, d)
        n = s.rstrip("%").split(",")[0]
        form = 1 if n[0] == "8" or n in ("1", "11") else 2 if n == "0" else 0
        return {"il": ("il ", "l’", "lo "), "al": ("al ", "all’", "allo ")}[prep][form] + s

    # ── per-firm detail, checked against the totals ──
    def cf_of(key):
        cf = DETAIL_CF.get(key) or {r["denom"]: r["cf"] for r in firms}.get(key)
        if cf not in by_cf:
            raise SystemExit(f"soe_firm_instr.json: no firm in soe.json is called {key!r}; add its tax code to DETAIL_CF")
        return cf

    detail = {}                                          # tax code: {instrument: [amount per year]}
    for key, parts in D.soe_firm.items():
        used = {i for v in parts.values() for i in v}
        detail[cf_of(key)] = {i: [parts.get(y, {}).get(i, 0) for y in years] for i in INSTR if i in used}
        got, want = sum(map(sum, detail[cf_of(key)].values())), by_cf[cf_of(key)]["esl_mld"]
        if abs(got - want) > 0.005:
            raise SystemExit(f"soe_firm_instr.json: {key} adds up to {got:.3f} bn, but soe.json gives {want:.3f} bn to tax code {cf_of(key)}")

    # ── numbers for the text ──
    Y = D.soe_year["by_year"]
    year_total = {y: sum(Y[y].values()) for y in years}
    legal, instr = ({b: [D.soe_dims[k]["by_year"][y][b] for y in years] for b in D.soe_dims[k]["by_year"][years[0]]} for k in ("legal", "instr"))
    crisis = sum(sum(v) for k, v in legal.items() if k in CRISIS)
    chains = sorted(D.soe_chain, key=lambda r: -r["esl_mld"])
    stack = sorted(chains, key=lambda r: list(CHAIN_C).index(r["tramite"]))       # in the columns: an order in which neighbouring colours stay apart
    chain = {r["tramite"]: r["esl_mld"] for r in chains}
    tone = CHAIN_C

    F = D.soe_dims["firm"]
    firm_years = [(name(by_cf[cf_of(c)]), [F["by_year"][y][k] for y in years]) for c, k in zip(F["firms_clean"], F["firms"])]
    big = [i for i, y in enumerate(years) if year_total[y] >= 1]                                   # years with at least one billion
    top_two = min(sum(sorted((v[i] for _, v in firm_years), reverse=True)[:2]) / year_total[years[i]] for i in big)
    leads = {}                                           # who comes first in each of those years
    for i in big:
        leads.setdefault(max(firm_years, key=lambda r: r[1][i])[0], []).append(years[i])
    split_years = [y for y in years if year_total[y] >= MIN_YEAR]
    ahead = {}                                           # which chain weighs most in each year
    for y in split_years:
        ahead.setdefault(max(Y[y], key=Y[y].get), []).append(y)

    regions = {}                                         # summed from the firms: by_regione is rounded and loses the smallest
    for r in firms:
        g = regions.setdefault(r["regione"], {"name": region(r["regione"], en), "esl": 0, "firms": 0, "n": 0, "top": name(r)})
        g["esl"], g["firms"], g["n"] = g["esl"] + r["esl_mld"], g["firms"] + 1, g["n"] + r["n"]
    regions = sorted(regions.values(), key=lambda g: -g["esl"])

    if "00811720580" not in by_cf:
        raise SystemExit("soe.json no longer has Enel (tax code 00811720580): the pages name it")
    enel = by_cf["00811720580"]["esl_mld"]
    peak = max(year_total, key=year_total.get)
    pi = years.index(peak)
    loan = detail["00811720580"]["Garanzia"][pi]         # the guarantee to Enel
    tim_loan = detail.get(TIM, {}).get("Garanzia", [0] * len(years))[years.index("2022")]       # SACE's guarantee, 30 June 2022
    held_by = {}                                         # the stakes of all the holders of a company, added up: Poste is 29.26% MEF and 35% CDP
    for k in D.graph["links"]:
        if k["quota"] is not None:
            held_by[k["target"]] = held_by.get(k["target"], 0) + k["quota"]
    stakes = [held_by[n["id"]] for n in D.graph["nodes"] if n["kind"] == "societa" and n["n"] and n["id"] in held_by]
    small = [x for x in stakes if x < 50]
    gdp = {y: year_total[y] / D.GDP[y] * 100 for y in years if y in D.GDP}
    until = t(f"Il {D.PARTIAL} si ferma {D.last[0]}.", f"{D.PARTIAL} stops at {D.last[1]}.") if D.PARTIAL else ""
    statali = dict(
        the=the, total=total, share=total / D.tot * 100, crisis=crisis, crisis_share=crisis / total * 100, register_crisis=(D.legal["COVID_TF"] + D.legal["UKRAINE_TF"]) / D.tot * 100,
        enel=enel, enel_share=enel / total * 100, enel_rest=enel - loan, tim=by_cf[TIM]["esl_mld"], tim_loan=tim_loan, tim_now=TIM_NOW, tim_2022=TIM_2022, minority=len(small), known=len(stakes), mef=chain["Diretta MEF"], groups=chain["Grandi gruppi (capofila)"],
        cdp=chain["Gruppo CDP"], mixed=chain["Mista (MEF + CDP)"], peak=peak, peak_gdp=gdp[peak], second=sorted(gdp, key=gdp.get)[-2], second_gdp=sorted(gdp.values())[-2], peak_date=t(*ENEL_DATE),
        loan=loan, loan_share=loan / year_total[peak] * 100, ahead="; ".join(f"{TO[k][en]} {t('nel', 'in')} {join(v)}" for k, v in sorted(ahead.items(), key=lambda kv: -len(kv[1]))),
        top_two=math.floor(top_two * 100), leads=join([f"{n} ({join(v)})" for n, v in leads.items()]), notified=sum(legal["OTHER_NOTIFIED"]),
        guarantee=sum(instr["GUARANTEE"]), guarantee_peak=instr["GUARANTEE"][pi], grant=sum(instr["GRANT"]),
        sace=D.sace["esl_mld"], gse=next(r["esl_mld"] for r in D.conc if r["conc"].startswith("GSE")), reg=regions, reg_share=(regions[0]["esl"] + regions[1]["esl"]) / total * 100,
        nodes=len(D.graph["nodes"]), links=len(D.graph["links"]))

    # ── sentences that state a fact in words ──
    of = {"Lazio": ("Enel", "Eni", "Leonardo", "Poste Italiane", "Ferrovie dello Stato Italiane"), "Lombardia": ("Open Fiber", "STMicroelectronics", "Snam")}
    where = {name(r): r["regione"] for r in firms}
    grants = {r["conc"]: r["esl_mld"] for r in D.conc}
    missing = [c for c in GRANTORS if c not in grants]
    if missing:
        raise SystemExit(f"concedenti.json no longer has {missing}, granting bodies on the MEF's list: see GRANTORS in controllate.py")
    granted = sum(grants[c] for c in GRANTORS)
    statali.update(granted=granted, granted_share=granted / D.tot * 100, mcc=grants[GRANTORS[0]])
    claim(peak == "2023" and loan > .8 * year_total[peak], "Il picco del 2023 è quasi per intero una sola operazione, la garanzia a Enel")
    claim(.6 < loan / enel < .72, "Enel: due terzi sono la garanzia del 2023, il resto capacità e MACSE")
    claim(ADDED <= {name(r) for r in firms}, "Sette società che il quadro non riporta sono state aggiunte")
    claim(tim_loan > .8 * by_cf[TIM]["esl_mld"] and abs(tim_loan - D.sace_to.get(TIM, 0)) < .01 and round(held_by["TIM"], 2) == TIM_NOW, "Gli aiuti a TIM sono quasi tutti la garanzia SACE del 2022; Poste ha l'87% delle azioni ordinarie")
    claim(grants[GRANTORS[0]] == max(grants.values()) and sum(D.misure[c]["esl_mld"] for c in SME_FUND if c in D.misure) > .6 * grants[GRANTORS[0]], "La prima concedente è Mediocredito Centrale, soprattutto con garanzie del Fondo PMI")
    claim(not any(n["n"] for n in D.graph["nodes"] if n["id"] in ("SACE", "GSE")) and {"SACE", "GSE"} <= {n["id"] for n in D.graph["nodes"]}, "SACE e GSE non hanno ricevuto aiuti")
    claim({name(r) for r in firms if r["tramite"].startswith("Mista")} == {"Eni", "Poste Italiane"}, "Eni e Poste, partecipate insieme da MEF e CDP")
    claim(max(chain, key=chain.get) == "Diretta MEF" and chain["Gruppo CDP"] > chain["Grandi gruppi (capofila)"], "Le partecipate dirette del MEF, poi il gruppo CDP, poi i grandi gruppi")
    claim(max(map(len, ahead.values())) <= len(split_years) / 2, "In percentuale nessuna catena prevale stabilmente")
    claim(top_two > .5, "Ogni anno, poche grandi operazioni")
    claim(max(instr["GRANT"]) < .5 * sum(instr["GRANT"]), "Le sovvenzioni sono distribuite su più anni")
    claim([g["name"] for g in regions[:2]] == [region(r, en) for r in of] and all(where.get(n) == r for r, ns in of.items() for n in ns), "Le grandi partecipate sono a Roma o in Lombardia")

    dated = t("Le quote sono quelle dell’elenco ufficiale: da allora alcune sono cambiate. Per le società che l’elenco non riporta vengono da Orbis (giugno 2026), da Eni o, per TIM, dalla società stessa (azioni ordinarie, settembre 2026).", "Stakes are those of the official table: some have changed since. For companies the table does not list, they come from Orbis (June 2026), from Eni or, for TIM, from the company itself (ordinary shares, September 2026).")
    statali["dated"] = dated

    # ── figures ──
    CSV_EN = {"statali-maggiori": "state-holdings-largest", "statali-catena": "state-holdings-by-chain", "statali-catena-anni": "state-holdings-chain-by-year", "statali-catena-quote": "state-holdings-chain-shares",
              "statali-imprese-anni": "state-holdings-companies-by-year", "statali-basi-anni": "state-holdings-legal-bases-by-year", "statali-strumenti-anni": "state-holdings-instruments-by-year", "statali-regioni": "state-holdings-by-region"}

    def figure(*args, **kw):                             # min-width lets the data table scroll on a phone instead of running off the page
        kw.setdefault("csv", t(args[0].replace("statali", "partecipate"), CSV_EN.get(args[0], args[0])))
        return B.figure(*args, **kw).replace('<details class="data">', '<details class="data" style="min-width:0">')

    def ruler():
        return B.ruler(D.tot, [(red, t("a partecipate pubbliche, quadri COVID e Ucraina", "to State holdings, COVID and Ukraine frameworks"), crisis),
                               (ink, t("a partecipate pubbliche, altre regole", "to State holdings, other rules"), total - crisis)], t("agli altri beneficiari", "to all other beneficiaries"))

    def facts():
        S = D.soe
        html = B.facts([
            (t("Società beneficiarie", "Companies receiving aid"), L.num(S["n_soe"]), t(f"{S['n_lvl1']} di primo livello, {S['n_lvl2']} di secondo, {S['n_lvl3']} di terzo", f"{S['n_lvl1']} at the first level, {S['n_lvl2']} at the second, {S['n_lvl3']} at the third")),
            (t("Aiuti ricevuti", "Aid received"), L.mld(total), t(f"{the('il', total / D.tot * 100, 1)} dell’intero registro", f"{L.pct(total / D.tot * 100, 1)} of the whole register")),
            (t("Concessioni", "Awards"), L.num(S["n_grants"])),
            (t("Attraverso CDP", "Through CDP"), L.mld(S["cdp_esl"]), t(f"di cui {L.mld(chain['Mista (MEF + CDP)'])} a Eni e Poste, quote miste", f"of which {L.mld(chain['Mista (MEF + CDP)'])} to Eni and Poste, mixed stakes"))])
        return html.replace('class="facts"', 'class="facts" style="grid-column:1 / span 4"', 1)          # under the heading, beside the text

    I_TONE = {k: INSTR_C[k] for k in ("Sovvenzione", "Garanzia", "Credito d'imposta", "Finanz. rischio", "Prestito")}
    I_KEY = {"GUARANTEE": "Garanzia", "GRANT": "Sovvenzione", "TAX_CREDIT": "Credito d'imposta", "LOAN": "Prestito", "RISK_FINANCE": "Finanz. rischio"}

    def held(r):
        """Who holds the stake and how big it is, in one clause."""
        who, mixed = via(r["via"], en), r["tramite"].startswith("Mista")
        who = t("al MEF", "the MEF") if who == "MEF" or mixed else t("a ", "") + who
        of = t(" della holding", " of the holding company") if r["cf"] in ("10354890963", "09320630966", "09291380153") else ""
        return t(f"Quota in mano {who}: {stake(r)}{of}", f"Stake held by {who}: {stake(r)}{of}") + (t(", oltre a quella di CDP", ", on top of CDP’s") if mixed else "")

    def drill():
        rows, info, table = [], {}, []
        for r in firms[:TOP]:
            rows.append({"id": r["cf"], "l": label(r), "v": r["esl_mld"], "tip": [held(r)]})
            where = f"{L.num(r['n'])} {t('concessione' if r['n'] == 1 else 'concessioni', 'award' if r['n'] == 1 else 'awards')}, {t('sede', 'based')} {based(r['regione'])}, ATECO {r['ateco']}."
            info[r["cf"]] = {"name": label(r), "info": f"{held(r).rstrip(chr(46))}. {where}", **({"v": detail[r["cf"]]} if r["cf"] in detail else {})}
            if r["cf"] in detail:
                table += [[label(r), pick(INSTR, k, en)] + [float(x) for x in v] + [math.fsum(v)] for k, v in detail[r["cf"]].items() if sum(v) >= .0005]
            else:
                table.append([label(r), t("tutti", "all")] + [None] * len(years) + [float(r["esl_mld"])])
        spec = {"rows": rows, "unit": t("mld", "bn"), "dec": 2, "years": years, "partial": D.PARTIAL, "firms": info, "series": [{"k": k, "label": pick(INSTR, k, en), "c": c} for k, c in I_TONE.items()],
                "none": t(f"La ripartizione per anno e strumento è disponibile solo per le prime {count(len(detail))} società.", f"The breakdown by year and instrument is available only for the {count(len(detail))} largest companies.")}
        names = "".join(f'<li><span class="l">{esc(r["l"])}</span><span class="v">{L.num(r["v"], 2)}</span></li>' for r in rows)
        box = B.chart("drill", spec, cls="drill-box")[:-6] + f'<div class="drill"><div class="rank" style="--rows:{len(rows)}"><ol>{names}</ol></div></div></div>'
        return figure("statali-maggiori", t("Le quindici maggiori, una per una", "The fifteen largest, one by one"), box,
                        t(f"Miliardi di euro. Scegli una società: per le prime {count(len(detail))} ci sono anche gli aiuti per anno e strumento", f"Billions of euro. Choose a company: for the top {count(len(detail))} you also see aid by year and instrument"), wide=True, note=dated,
                        table=([t("Società", "Company"), t("Strumento", "Instrument")] + [(y, 3) for y in years] + [(t("totale, mld €", "total, €bn"), 3)], table))

    narrow = '<span style="font-stretch:80%">' + t("società", "firms") + "</span>"                        # heading of a 48px column: short

    def members(n, awards):
        return t(f"{L.num(n) if n != 1 else 'Una'} società, {L.num(awards)} concession{'i' if awards != 1 else 'e'}", f"{L.num(n)} compan{'ies' if n != 1 else 'y'}, {L.num(awards)} award{'s' if awards != 1 else ''}")

    def chain_list():
        rows = [{"l": pick(CHAIN, r["tramite"], en), "v": r["esl_mld"], "n": r["n_firms"], "c": tone[r["tramite"]], "tip": [members(r["n_firms"], r["n_grants"])]} for r in chains]
        return figure("statali-catena", t("Aiuti per catena di partecipazione", "Aid by chain of ownership"), B.ranked(rows, 1, t("mld", "bn"), head=bn, head2=narrow, lw=248),
                        t("Chi detiene la partecipazione pubblica", "Who holds the State’s stake"),
                        table=([t("Catena", "Chain"), t("società", "firms"), t("concessioni", "awards"), (bn, 3)], [[pick(CHAIN, r["tramite"], en), r["n_firms"], r["n_grants"], float(r["esl_mld"])] for r in chains]))

    series = [{"k": r["tramite"], "label": pick(CHAIN, r["tramite"], en), "c": tone[r["tramite"]]} for r in stack]
    legend = [(s["c"], s["label"]) for s in series]

    def chain_years():
        spec = {"years": years, "partial": D.PARTIAL, "series": series, "v": {s["k"]: [Y[y][s["k"]] for y in years] for s in series},
                "cap2": [f"{L.num(gdp[y], 2)}% {t('PIL', 'GDP')}" if gdp.get(y, 0) >= MIN_GDP else None for y in years]}
        rows = [[s["label"]] + [float(Y[y][s["k"]]) for y in years] for s in series] + [[t("Totale in % del PIL", "Total as % of GDP")] + [float(gdp[y]) if y in gdp else None for y in years]]
        return figure("statali-catena-anni", t("Aiuti per anno e catena di partecipazione", "Aid by year and chain of ownership"),
                        B.chart("years", spec, h=380, hm=300, label=t("Colonne per anno, divise per catena di partecipazione", "Columns by year, split by chain of ownership")),
                        t('Miliardi di euro per anno di concessione<span class="wide-only">, e quota del PIL</span>', 'Billions of euro by year of award<span class="wide-only">, and share of GDP</span>'), key=legend,
                        note='<span class="wide-only">' + t(f"La quota del PIL è omessa dove è sotto lo {L.num(MIN_GDP, 2)}%", f"The share of GDP is left out where it is below {L.num(MIN_GDP, 2)}%") + "".join(t(f" e per il {y}, {'anno incompleto' if y == D.PARTIAL else 'di cui manca ancora il PIL'}", f" and for {y}, {'an incomplete year' if y == D.PARTIAL else 'whose GDP is not out yet'}") for y in D.no_gdp) + "."
                        + '</span><span class="narrow">' + t("La quota del PIL è nella tabella dei dati.", "The share of GDP is in the data table.") + "</span>",
                        table=([t("Catena", "Chain")] + [(y, 3) for y in years], rows))

    def chain_shares():
        left = [y for y in years if y not in split_years]
        spec = {"years": split_years, "pct": True, "partial": D.PARTIAL, "series": series, "v": {s["k"]: [Y[y][s["k"]] for y in split_years] for s in series}}
        rows = [[s["label"]] + [float(Y[y][s["k"]] / year_total[y] * 100) for y in split_years] for s in series]
        sub = t("Percentuale degli aiuti dell’anno", "Percentage of each year’s aid") + (t(f". {'Omesso' if len(left) == 1 else 'Omessi'} {join(['il ' + y for y in left])}, meno di {L.num(MIN_YEAR, 2)} mld", f". {join(left)} left out, less than €{L.num(MIN_YEAR, 2)}bn") if left else "")
        return figure("statali-catena-quote", t("Peso di ogni catena", "Weight of each chain"),
                        B.chart("years", spec, h=340, hm=300, label=t("Composizione percentuale per anno e catena di partecipazione", "Percentage split by year and chain of ownership")), sub, key=legend,
                        table=([t("Catena", "Chain")] + [(y, 1) for y in split_years], rows))

    def strips(id, title, sub, head, rows):
        body = B.strips(years, rows, 1, all=True)          # print every visible value
        table = [[r[0]] + [float(x) for x in r[1]] + [float(sum(r[1]))] for r in rows]
        return figure(id, title, body, sub, note=until, table=([head] + [(y, 3) for y in years] + [(t("totale", "total"), 3)], table))

    def firm_strips():
        others = len(firms) - len(firm_years)
        rows = [(n, v, ink) for n, v in firm_years] + [(t(f"Altre {others} società", f"{others} other companies"), [F["other_by_year"][y] for y in years], "var(--s3)")]
        return strips("statali-imprese-anni", t(f"Le prime {count(len(firm_years))} società e tutte le altre", f"The top {count(len(firm_years))} companies and all the others"),
                      t("Miliardi di euro per anno, stessa scala in tutte le righe", "Billions of euro by year, same scale in every row"), t("Società", "Company"), rows)

    def legal_strips():
        rows = [(pick(LEGAL, k, en), v, LEGAL_C[k]) for k, v in sorted(legal.items(), key=lambda kv: -sum(kv[1]))]
        return strips("statali-basi-anni", t("Basi giuridiche europee", "EU legal bases"), t("Miliardi di euro per anno. In rosso chiaro i quadri per il COVID-19 e per l’Ucraina", "Billions of euro by year. The COVID-19 and Ukraine frameworks are in light red"), t("Base giuridica", "Legal basis"), rows)

    def instr_strips():
        rows = [(pick(INSTR, k, en), v, I_TONE[I_KEY[k]]) for k, v in sorted(instr.items(), key=lambda kv: -sum(kv[1]))]
        return strips("statali-strumenti-anni", t("Strumenti di aiuto", "Aid instruments"), t("Miliardi di euro per anno", "Billions of euro by year"), t("Strumento", "Instrument"), rows)

    def region_list():
        rows = [{"l": g["name"], "v": round(g["esl"], 4), "n": g["firms"], "tip": [members(g["firms"], g["n"]), t(f"Prima per importo: {g['top']}", f"Largest: {g['top']}")]} for g in regions]
        return figure("statali-regioni", t("Aiuti e numero di società per regione", "Aid and number of companies by region"), B.ranked(rows, 2, t("mld", "bn"), head=bn, head2=narrow), t("Una regione per società, di solito quella della sede", "One region per company, usually that of its registered office"),
                        table=([t("Regione", "Region"), t("società", "firms"), t("concessioni", "awards"), t("prima società", "largest company"), (bn, 4)], [[g["name"], g["firms"], g["n"], g["top"], float(g["esl"])] for g in regions]))

    def full_list():
        level = t("I: quota diretta di un ministero. II: partecipata di un grande gruppo. III: partecipata di secondo grado, per esempio nella catena di CDP", "I: direct stake of a ministry. II: held by a large group. III: held through a second company, for instance in the CDP chain")
        pin = ' style="position:sticky;left:0;background:var(--sheet);box-shadow:1px 0 0 var(--line)"'     # the name stays in view when the table scrolls sideways on a small screen
        num = ' class="num"'
        head = [(t("Società", "Company"), pin), (t("Milioni di €", "€ million"), num), (t("Concessioni", "Awards"), num), (t("Quota", "Stake"), num), (t("Tramite", "Held through"), ' style="padding-left:24px"'),
                (f'<abbr title="{level}">{t("Livello", "Level")}</abbr>', ""), (t("Regione", "Region"), ""), ("ATECO", "")]
        rows = []
        for i, r in enumerate(firms):
            v = r["esl_mld"] * 1000
            rows.append(f'<tr{" class=extra" if i >= SHOWN else ""}><td{pin} title="{esc(r["denom_full"].strip(chr(34)))}">{esc(label(r))}</td><td class="num" data-v="{v:.1f}">{L.num(v, 1) if v >= .05 else "<" + L.num(.1, 1)}</td><td class="num" data-v="{r["n"]}">{L.num(r["n"])}</td><td class="num">{stake(r)}</td>'
                        f'<td style="white-space:nowrap;padding-left:24px">{esc(via(r["via"], en))}</td><td>{r["level"]}</td><td style="white-space:nowrap">{esc(region(r["regione"], en))}</td><td>{r["ateco"]}</td></tr>')
        th = "".join(f'<th scope="col"{a}>{h}</th>' for h, a in head)
        body = (f'<p class="note swipe">{t("Scorri di lato per vedere le altre colonne", "Swipe sideways to see the other columns")}</p><div class="tbl-wrap" id="statali-tabella"><table data-name="{t("partecipate-elenco", "state-holdings-list")}" style="min-width:880px"><thead><tr>{th}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
                f'<button class="btn" style="margin-top:24px" type="button" data-all="statali-tabella">{t(f"Mostra tutte le {len(firms)} società", f"Show all {len(firms)} companies")}</button>')
        return figure("statali-elenco", t(f"Le {len(firms)} società beneficiarie", f"The {len(firms)} companies receiving aid"), body, t("In ordine di importo ricevuto", "Ranked by amount received"), wide=True,
                        src=f'<button class="csv" type="button">{t("Scarica CSV", "Download CSV")}</button>')

    return dict(statali=statali, statali_ruler=ruler, statali_facts=facts, statali_drill=drill, statali_chain=chain_list, statali_chain_years=chain_years, statali_chain_shares=chain_shares,
                statali_firms=firm_strips, statali_legal=legal_strips, statali_instr=instr_strips, statali_regions=region_list, statali_list=full_list)
