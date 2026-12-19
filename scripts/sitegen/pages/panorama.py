"""Overview: who receives aid, in which sectors, for what purpose."""
from ..data import region
from ..engine import claim
from ..names import english, WITH
from ..terms import INSTR, INSTR_C, LEGAL_C, LEGAL_SHORT, MACRO, MACRO_C, pick, sector


def figures(D, L, B):
    t, en = L.t, L.en
    red, ink, strong, slate = (f"var(--{c})" for c in ("red", "s1", "s0", "slate"))

    def swipe(what):
        """On a phone the flow charts are wider than the screen."""
        return f'<p class="note narrow" style="margin-bottom:8px">{t("Scorri di lato per vedere", "Swipe sideways to see")} {what}</p>'

    # ── sentences that state a fact in words ──
    sace = {r.name: D.sace_to.get(r.cf, 0) for r in D.top[:2]}                    # how much of the first two amounts is SACE guarantees
    claim(list(sace) == ["Enel", "Stellantis Europe (ex FCA Italy)"] and all(v > .6 * r.v for v, r in zip(sace.values(), D.top)), "Molti importi comprendono garanzie SACE contate per intero, come quelli di Enel e Stellantis")
    first_two = [(v, r.v) for v, r in zip(sace.values(), D.top)]

    def top20():
        rows = [{"l": english(r.name, en) + WITH.get(r.cf, ("", ""))[en], "v": r.v, "c": strong if r.public else ink, "tip": [t("Regione dell’ultimo aiuto: ", "Region of latest award: ") + region(r.reg, en), t("Partecipata pubblica", "State holding") if r.public else t("Non è tra le partecipate pubbliche", "Not among the State holdings")]} for r in D.top[:20]]
        return B.figure(
            "top20", t("I venti maggiori beneficiari", "The twenty largest beneficiaries"), B.ranked(rows, 1, L.t("mld", "bn")), t("Miliardi di euro", "Billions of euro"),
            key=[(strong, t("Partecipate pubbliche", "State holdings")), (ink, t("Altri", "Others"))],
            note=t(f"Vercelli srl ({L.num(D.vercelli, 2)} mld) e BAR.MA snc ({L.num(D.barma, 2)}), con ogni probabilità errori di inserimento, sono escluse dalla classifica e restano nei totali. Le partecipate pubbliche sono quelle dell’elenco del MEF e sette aggiunte: non ne fanno parte le società dei comuni (A2A) né FiberCop, di cui il MEF ha una quota.",
                   f"Vercelli srl (€{L.num(D.vercelli, 2)}bn) and BAR.MA snc (€{L.num(D.barma, 2)}bn), in all likelihood data-entry errors, are left out of the ranking and stay in the totals. State holdings are those on the MEF’s list plus seven additions: they include neither municipal companies (A2A) nor FiberCop, in which the MEF has a stake."),
            table=([t("Beneficiario", "Beneficiary"), t("Regione dell’ultimo aiuto", "Region of latest award"), "ATECO", t("Partecipata pubblica", "State holding"), (t("mld €", "€bn"), 3)],
                   [[english(r.name, en) + WITH.get(r.cf, ("", ""))[en], region(r.reg, en), r.ateco, t("sì", "yes") if r.public else "no", r.v] for r in D.top[:20]]))

    def top_facts():
        pub = [r for r in D.top[:20] if r.public]
        return B.facts([
            (t(f"Primo beneficiario, {D.top[0].name}", f"Top beneficiary, {D.top[0].name}"), L.mld(D.top[0].v)),
            (t("Quota dei primi 30", "Share of the top 30"), L.pct(D.rankings["top30_pct"], 1), t(f"{L.pct(D.rankings['top30_pct_no_guarantee'], 1)} senza contare le garanzie", f"{L.pct(D.rankings['top30_pct_no_guarantee'], 1)} leaving out guarantees")),
            (t("Partecipate pubbliche nei primi 20", "State holdings in the top 20"), str(len(pub)), t(f"ricevono il {L.pct(sum(r.v for r in pub) / D.tot * 100, 1)} di tutti gli aiuti", f"they receive {L.pct(sum(r.v for r in pub) / D.tot * 100, 1)} of all aid"))])

    def sectors():
        rows = sorted(D.sect.values(), key=lambda r: -r["esl"])
        data = [{"l": sector(r["name"], en), "v": r["esl"], "parts": [r["crisis"], r["struct"]]} for r in rows]
        s = [(t("Risposta alle crisi", "Crisis response"), red), (t("Aiuti ordinari", "Ordinary aid"), ink)]
        return B.figure("settori", t("Aiuti per settore", "Aid by sector"), B.ranked(data, 1, L.t("mld", "bn"), series=s), t("Miliardi di euro, settore indicato in ogni concessione", "Billions of euro, by the sector recorded on each award"), key=[(c, a) for a, c in s],
                        table=([t("Settore", "Sector"), (t("crisi, mld €", "crisis, €bn"), 2), (t("ordinari, mld €", "ordinary, €bn"), 2), (t("totale, mld €", "total, €bn"), 2)], [[sector(r["name"], en), r["crisis"], r["struct"], r["esl"]] for r in rows]))

    def ateco():
        rows = [{"l": sector(r["name"], en), "small": r["div"], "v": r["esl"]} for r in D.ateco]
        bars, rest = D.ateco_exact["I.56"], {k: v for k, v in D.ateco_exact.items() if k != "I.56"}
        place = lambda v: 1 + sum(x > v for x in rest.values())
        claim((place(bars), place(bars - D.barma)) == (6, 8), "Senza BAR.MA la ristorazione passa dal sesto all’ottavo posto")
        return B.figure("ateco", t("Le quindici divisioni ATECO più sostenute", "The fifteen most supported ATECO divisions"), B.ranked(rows, 1, L.t("mld", "bn"), share=D.tot, head=t("mld €", "€bn"), lw=280), t("Miliardi di euro e quota del totale", "Billions of euro and share of the total"),
                        note=t(f"La ristorazione comprende i {L.num(D.barma, 2)} mld di BAR.MA snc, un probabile errore di inserimento: senza, vale {L.mld(bars - D.barma)} e passa dal sesto all’ottavo posto.",
                               f"Restaurants and bars include the €{L.num(D.barma, 2)}bn of BAR.MA snc, most likely a data-entry error: without it they are worth {L.mld(bars - D.barma)} and move from sixth to eighth place."),
                        table=([t("Divisione", "Division"), "ATECO", (t("mld €", "€bn"), 2), (t("quota %", "share %"), 1)], [[sector(r["name"], en), r["div"], r["esl"], r["esl"] / D.tot * 100] for r in D.ateco]))

    def flow_sectors():
        N = D.sankey["nodes"]
        nodes = [{"name": pick({**LEGAL_SHORT, **INSTR}, n["name"], en) if n["col"] < 2 else sector(n["name"], en), "col": n["col"],
                  "c": LEGAL_C[n["name"]] if n["col"] == 0 else INSTR_C[n["name"]] if n["col"] == 1 else slate} for n in N]
        links = [{"source": k["source"], "target": k["target"], "value": round(k["value"], 3)} for k in D.sankey["links"]]
        lab = t("Diagramma di flusso: dalla base giuridica allo strumento al settore", "Flow diagram from legal basis to instrument to sector")
        return B.figure("flusso-settori", t("Dalla regola europea allo strumento, fino al settore", "From the EU rule to the instrument to the sector"),
                        swipe(t("strumenti e settori", "instruments and sectors")) + B.chart("flow", {"nodes": nodes, "links": links, "pad": 14, "left": t(140, 164), "right": 150}, h=560, label=lab, cls="plot scroll-x"),
                        t("Lo spessore è in miliardi di euro. A sinistra i colori sono quelli delle regole, in rosso chiaro i quadri COVID-19 e Ucraina; a destra quelli degli strumenti", "Thickness is in billions of euro. On the left the colours are those of the rules, light red for the COVID-19 and Ukraine frameworks; on the right, those of the instruments"),
                        note=t(f"Sono omessi i flussi sotto 0,3 mld, {L.num(D.sankey['omitted_mld'], 1)} mld in tutto: i totali accanto ai nomi contano solo quelli visibili.", f"Flows below €0.3bn are left out, €{L.num(D.sankey['omitted_mld'], 1)}bn in total: the totals next to the names count only the visible ones."), wide=True,
                        table=([t("Da", "From"), t("A", "To"), (t("mld €", "€bn"), 2)], [[nodes[k["source"]]["name"], nodes[k["target"]]["name"], float(k["value"])] for k in sorted(links, key=lambda k: -k["value"])]))

    ORDER = sorted(D.macro, key=lambda k: -D.macro[k])

    def objectives():
        rows = [{"l": pick(MACRO, k, en), "v": D.macro[k], "c": MACRO_C[k]} for k in ORDER]
        return B.figure("obiettivi", t("Aiuti per obiettivo", "Aid by objective"), B.ranked(rows, 1, L.t("mld", "bn"), share=D.tot, head=t("mld €", "€bn"), lw=280), t("Miliardi di euro, gli obiettivi del registro riuniti in sette gruppi", "Billions of euro, the register’s objectives in seven groups"),
                        note=t(f"Il registro assegna il mercato della capacità ({L.mld(D.capacity)}) e gli accumuli MACSE ({L.mld(D.overrides['35957']['esl_mld'])}) all’obiettivo «importante progetto di comune interesse europeo». Qui sono contati in ambiente ed energia, perché servono alla sicurezza del sistema elettrico.",
                               f"The register files the capacity market ({L.mld(D.capacity)}) and MACSE storage ({L.mld(D.overrides['35957']['esl_mld'])}) under “important project of common European interest”. Here they count as environment and energy, because they serve the security of the power system."),
                        table=([t("Obiettivo", "Objective"), (t("mld €", "€bn"), 2), (t("quota %", "share %"), 1)], [[pick(MACRO, k, en), D.macro[k], D.macro[k] / D.tot * 100] for k in ORDER]))

    def objectives_year():
        ys = [y for y in D.years if y > "2016"]
        v = {k: [round(D.macro_year[k].get(y, 0), 3) for y in ys] for k in MACRO_C}
        spec = {"years": ys, "partial": D.PARTIAL, "v": v, "series": [{"k": k, "label": pick(MACRO, k, en), "c": MACRO_C[k]} for k in MACRO_C]}
        return B.figure("obiettivi-anni", t("Gli stessi obiettivi, anno per anno", "The same objectives, year by year"),
                        B.chart("years", spec, h=400, hm=300, label=t("Colonne per anno, divise per obiettivo", "Columns by year, split by objective")),
                        t("Miliardi di euro, con gli stessi colori dell’elenco qui sopra. Nel 2026 il verde è in gran parte biometano del PNRR", "Billions of euro, in the same colours as the list above. In 2026 the green is mostly Recovery Plan biomethane"),
                        note=t(f"Il 2016, {L.mld(D.yearly['2016']['esl'])}, è omesso e il 2017 è incompleto: il registro è operativo da agosto 2017. Due probabili errori pesano sulle colonne: Vercelli srl, {L.num(D.vercelli, 2)} mld di ambiente ed energia nel 2021, e BAR.MA snc, {L.num(D.barma, 2)} di risposta alle crisi nel 2025. L’anno è quello della data nel registro: {L.mld(D.legal_year['2024']['COVID_TF'])} di aiuti COVID risultano nel 2024.",
                               f"2016, {L.mld(D.yearly['2016']['esl'])}, is left out and 2017 is incomplete: the register has been in operation since August 2017. Two likely errors weigh on the columns: Vercelli srl, €{L.num(D.vercelli, 2)}bn of environment and energy in 2021, and BAR.MA snc, €{L.num(D.barma, 2)}bn of crisis response in 2025. Years are those of the dates in the register: {L.mld(D.legal_year['2024']['COVID_TF'])} of COVID aid is dated 2024."),
                        table=([t("Obiettivo", "Objective")] + [(y, 2) for y in ys], [[pick(MACRO, k, en)] + [float(x) for x in v[k]] for k in ORDER]))

    def flow_objectives():
        legal, obj = {}, {}
        for k, v in D.legal_obj.items():
            a, b = k.split("|", 1)
            legal[a], obj[b] = legal.get(a, 0) + v, obj.get(b, 0) + v
        ls, os = sorted(legal, key=lambda k: -legal[k]), sorted(obj, key=lambda k: -obj[k])
        nodes = [{"name": pick(LEGAL_SHORT, k, en), "col": 0, "c": LEGAL_C[k]} for k in ls] + [{"name": pick(MACRO, k, en), "col": 1, "c": MACRO_C[k]} for k in os]
        links = [{"source": ls.index(k.split("|", 1)[0]), "target": len(ls) + os.index(k.split("|", 1)[1]), "value": round(v, 3)} for k, v in D.legal_obj.items()]
        return B.figure("flusso-obiettivi", t("Quale regola per quale obiettivo", "Which rule for which objective"),
                        swipe(t("gli obiettivi", "the objectives")) + B.chart("flow", {"nodes": nodes, "links": links, "pad": 16, "left": t(150, 164), "right": 290}, h=440, label=t("Diagramma di flusso dalla base giuridica all’obiettivo", "Flow diagram from legal basis to objective"), cls="plot scroll-x"),
                        t("Lo spessore è in miliardi di euro", "Thickness is in billions of euro"), wide=True,
                        table=([t("Base giuridica", "Legal basis"), t("Obiettivo", "Objective"), (t("mld €", "€bn"), 2)], [[nodes[k["source"]]["name"], nodes[k["target"]]["name"], float(k["value"])] for k in sorted(links, key=lambda k: -k["value"])]))

    return dict(public_top20=sum(r.public for r in D.top[:20]), first_two=first_two, top20=top20, top_facts=top_facts, sectors=sectors, ateco=ateco, flow_sectors=flow_sectors, objectives=objectives, objectives_year=objectives_year, flow_objectives=flow_objectives)
