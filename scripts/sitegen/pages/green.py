"""Energy and environment, the ten largest schemes of the register, digital."""
from ..data import at, month, region
from ..engine import claim, esc
from ..names import english, nice, WITH
from ..terms import CONC, MEASURES, pick
from .home import biomethane_note
from .quadro import il_pct

# ── facts that no datamart holds: checked on the raw register files in December 2026, update them with the data ──
# Nearly all of the 494 biomethane awards of 2026 carry one of these two dates.
BIO_DAYS = ("11\u00a0maggio o 5\u00a0giugno", "11\u00a0May or 5\u00a0June")
# What makes the digital peaks. December 2020: 88% SME Guarantee Fund. June 2022: 2.0 of 2.9 bn is SACE's guarantee
# to TIM, dated 30 June. August 2022: 99% the two network plans. The amounts on the chart come from the data.
PEAK_COVID, PEAK_TIM, PEAK_NETWORKS = "2020-12", "2022-06", "2022-08"
TIM = "00488410010"
# Of "other divisions": ultra-fast broadband for areas without private networks (CAR 2324), filed under F.42 civil engineering, € bn
OPEN_FIBER_F42 = 2.2
# The main digital programmes, with the register codes (CAR) that carry them. Tax credits open to every firm
# (Transition 4.0 for capital goods, Transition 5.0, R&D) are general measures, not State aid: no scheme with
# those titles is in the register.
PROGRAMMES = [
    ("Reti", "Networks", "Banda ultra larga: Italia a 1 Giga e Italia 5G, finanziati dal PNRR, e la strategia per le aree bianche",
     "Ultra-fast broadband: the Recovery Plan’s Italia a 1 Giga and Italia 5G, and the earlier plan for areas without private networks", ["22938", "23224", "2324"]),
    ("Cinema", "Film and TV", "Credito d’imposta per cinema e audiovisivo, legge 220/2016: la voce più grande della divisione J.59",
     "Tax credit for film and audiovisual production, Law 220/2016: the largest item in ATECO division J.59",
     ["21778", "21799", "21984", "30671", "30669", "21310", "24093", "31046", "25348", "24111"]),
    ("4.0", "4.0", "Transizione 4.0: nel registro c’è il credito per la formazione, non quello per i beni strumentali",
     "Transition 4.0: the register holds the tax credit for training, not the one for capital goods", ["16348"]),
    ("Connettività", "Connectivity", "Connettività per le scuole e voucher per le PMI. I fondi per PagoPA e app IO vanno a enti pubblici e non sono nel registro",
     "Broadband for schools and vouchers for SMEs. Funds for the PagoPA and IO apps go to public bodies and are not in the register", ["17348", "22941"]),
    ("R&S", "R&D", "Credito d’imposta per ricerca, sviluppo, innovazione e design: nel registro c’è solo la parte per Mezzogiorno e aree del sisma",
     "Tax credit for research, development, innovation and design: the register holds only the part for the South and the earthquake areas", ["24953", "20975"]),
    ("5.0", "5.0", "Transizione 5.0, 2024–2025: investimenti digitali che riducono i consumi di energia",
     "Transition 5.0, 2024–2025: digital investment that cuts energy use", []),
]
DIVISIONS = [                              # ATECO divisions that enter the digital scope whatever the aid is for
    (("J.58",), ("Editoria", "Publishing")), (("J.59", "J.60"), ("Cinema, TV e radio", "Film, TV and radio")),
    (("J.61",), ("Telecomunicazioni", "Telecommunications")), (("J.62",), ("Software e consulenza IT", "Software and IT consulting")),
    (("J.63",), ("Dati e servizi d’informazione", "Data and information services")), (("M.72",), ("Ricerca e sviluppo", "Research and development")),
]
BODIES = {                                 # granting bodies, by the start of their name in the register
    "Agenzia delle Entrate": ("Agenzia delle Entrate", "Revenue Agency"), "INPS": ("INPS", "INPS, social security"), "INAIL": ("INAIL", "INAIL"),
    "Ministero dell'Ambiente": ("Ministero dell’Ambiente", "Ministry of the Environment"), "Ministero della transizione": ("Ministero della Transizione", "Ministry of Ecological Transition"),
    "Ministero delle Imprese": ("Ministero delle Imprese", "Ministry of Enterprises"), "Ministero del turismo": ("Ministero del Turismo", "Ministry of Tourism"), "Regione Puglia": ("Regione Puglia", "Apulia region"),
}
# EU State aid case of each scheme, field COD_CE_MISURA of the register
CASES = {"12627": "SA.56966", "16978": "SA.56963", "24991": "SA.100704", "18730": "SA.63597", "24682": "SA.104722", "16615": "SA.57625", "15884": "SA.57717", "24646": "SA.105124",
         "12527": "SA.53821", "20177": "SA.62668"}
WORDS = ("zero uno due tre quattro cinque sei sette otto nove dieci".split(), "none one two three four five six seven eight nine ten".split())


def figures(D, L, B):
    t, en = L.t, L.en
    red, green_c, digital_c, other, s3 = (f"var(--{c})" for c in ("red", "green", "sky", "yellow", "s3"))
    unit, eur = t("mld", "bn"), t("mld €", "€bn")
    green, strict, digital = D.meta["esl_green_mld"], D.meta["esl_green_strict_mld"], D.meta["esl_digital_mld"]

    def body(raw):
        hit = next((v for k, v in BODIES.items() if raw.lower().startswith(k.lower())), None)
        return CONC.get(raw) or (hit[en] if hit else raw.split(" - ")[0].strip().replace("'", "’"))

    def bene(field):
        """One field of the beneficiary file by tax code. Never pass its rows on: they also hold licensed identifiers."""
        return {r["cf"]: r[field] for r in D.J("beneficiari_top.json")}

    def twin_rulers():
        return B.rulers(D.tot, [(green_c, t("perimetro green", "green scope"), green), (digital_c, t("perimetro digitale", "digital scope"), digital)])

    # ── energy and environment ──
    bodies = sorted(D.conc, key=lambda r: -r["green_mld"])
    capacity = {y: v for y, v in D.overrides["12527"]["by_year"].items() if y < D.bio_year}
    cap_years = sorted(sorted(capacity, key=lambda y: -capacity[y])[:2])                   # the two big auctions
    guarantors = sum(r["green_mld"] for r in D.conc if r["conc"] in ("MedioCredito Centrale SpA", "SACE SpA"))
    year = D.yearly[D.bio_year]["green"]
    division = {r["ateco"]: r for r in D.J("by_ateco.json")}
    green_nums = dict(total=green, strict=strict, share=green / D.tot * 100, capacity=D.capacity / green * 100, year=year, bio_year=D.bio_in_year / year * 100, bio_n=D.bio_awards, bio_days=t(*BIO_DAYS), building=division["F.43"]["esl_mld"],
                      bio_mean=D.bio_in_year / D.bio_awards * 1000, intensive=sum(D.scheme(c, "relief to energy-intensive firms") for c in ("2172", "33108")), bio_broad=D.bio / green * 100, bio_strict=D.bio / strict * 100)
    tariff = t("gli importi indicano 15 anni di tariffa registrati insieme", "the amounts indicate 15 years of tariff booked at once")

    def green_facts():
        first, top = bodies[0], D.rankings["green"][0]
        name = nice(top["denom"], top["cf"])
        return B.facts([
            (t("Definizione larga", "Broad definition"), L.mld(green), t(f"{L.pct(green_nums['share'], 1)} dell’ESL totale", f"{L.pct(green_nums['share'], 1)} of total GGE")),
            (t("Concessioni", "Awards"), L.mln(D.meta["n_green"] / 1e6), t(f"{L.pct(D.meta['n_green'] / D.n * 100, 1)} del totale", f"{L.pct(D.meta['n_green'] / D.n * 100, 1)} of the total")),
            (t(f"Primo concedente, {body(first['conc'])}", f"Top granting body, {body(first['conc'])}"), L.mld(first["green_mld"]),
             t(f"{L.il_pct(first['pct_green'])} dei suoi aiuti è nel perimetro", f"{L.pct(first['pct_green'])} of its aid is in the scope")),
            (t(f"Primo beneficiario, {name}", f"Top beneficiary, {name}"), L.mld(top["esl_mld"]))])

    def green_months():
        rows = {r["mese"]: r for r in D.green_m}
        by = {m: rows[m]["broad_mld"] or 0 for m in D.months}
        peak = lambda y: max((m for m in D.months if m[:4] == y), key=by.get)
        a, b = cap_years
        notes = [{"m": peak(D.bio_year), "side": "left", "dx": 18, "dy": 14, "t": t(f"Biometano PNRR, {D.bio_year}", f"Recovery Plan biomethane, {D.bio_year}"), "s": t("biometano PNRR", "biomethane"),
                  "l": biomethane_note(D, L)},
                 {"m": peak(a), "side": "right", "dx": 16, "dy": -64, "t": t("Mercato della capacità", "Capacity market"), "s": t("capacità", "capacity"),
                  "l": [t(f"{L.num(capacity[a], 1)} miliardi nel {a} e {L.num(capacity[b], 1)} nel {b},", f"€{L.num(capacity[a], 1)} billion in {a} and €{L.num(capacity[b], 1)} billion in {b},"), t("fuori dalla definizione stretta", "outside the strict definition")]}]
        spec = {"from": D.months[0], "series": [{"k": "g", "label": t("perimetro green", "green scope"), "c": green_c}], "v": {"g": list(by.values())}, "notes": notes}
        return B.figure("green-mesi", t("Il perimetro green, mese per mese", "The green scope, month by month"),
                        B.chart("months", spec, h=400, hm=300, label=t("Aiuti per mese nel perimetro green, in miliardi di euro", "Aid by month in the green scope, in billions of euro")),
                        t(f"Miliardi di euro, definizione larga, {D.span[0]}", f"Billions of euro, broad definition, {D.span[1]}"), note=D.cut[en],
                        table=([t("Mese", "Month"), (t("larga, mld €", "broad, €bn"), 3), (t("stretta, mld €", "strict, €bn"), 3)], [[m, float(rows[m]["broad_mld"] or 0), float(rows[m]["strict_mld"] or 0)] for m in D.all_months]))

    def green_top():
        strictly = bene("green_s")
        top = [[english(nice(r["denom"], r["cf"]), en) + WITH.get(r["cf"], ("", ""))[en], r["esl_mld"], strictly.get(r["cf"])] for r in D.rankings["green"][:15]]
        rows = [{"l": n, "v": v, "c": green_c, "tip": None if s is None else [t(f"{L.num(s, 2)} mld nella definizione stretta", f"€{L.num(s, 2)}bn in the strict definition")]} for n, v, s in top]
        wrong = t(f"Vercelli srl, {L.num(D.vercelli, 2)} mld nel 2021, è esclusa dalla classifica: con ogni probabilità è un errore di inserimento. ", f"Vercelli srl, €{L.num(D.vercelli, 2)}bn in 2021, is left out of the ranking: in all likelihood it is a data-entry error. ")
        return B.figure("green-beneficiari", t("I maggiori beneficiari degli aiuti green", "The largest beneficiaries of green aid"), B.ranked(rows, 2, unit), t("Primi quindici, miliardi di euro, definizione larga", "Top fifteen, billions of euro, broad definition"),
                        note=wrong + t(f"Per i produttori di biometano {tariff}.", f"For biomethane producers {tariff}."),
                        table=([t("Beneficiario", "Beneficiary"), (t("larga, mld €", "broad, €bn"), 3), (t("stretta, mld €", "strict, €bn"), 3)], top))

    def green_bodies():
        top = bodies[:10]
        rows = [{"l": body(r["conc"]), "v": r["green_mld"], "n": r["pct_green"], "c": green_c, "tip": [t(f"{L.pct(r['pct_green'])} dei suoi aiuti", f"{L.pct(r['pct_green'])} of its aid")]} for r in top]
        return B.figure("green-concedenti", t("Chi concede gli aiuti green", "Who grants green aid"), B.ranked(rows, 1, unit, head=eur, head2="%"),
                        t("Primi dieci enti, miliardi di euro. A destra, la quota green dei loro aiuti", "Top ten bodies, billions of euro. On the right, the green share of their aid"),
                        note=t(f"Per i {L.mld(D.bio)} di biometano del GSE {tariff}. Mediocredito Centrale e SACE, {il_pct(L, guarantors / green * 100)} del perimetro, ci entrano con le garanzie alle imprese di questi settori.",
                               f"For the GSE’s {L.mld(D.bio)} of biomethane {tariff}. Mediocredito Centrale and SACE, {L.pct(guarantors / green * 100)} of the scope, are here for their guarantees to firms in these sectors."),
                        table=([t("Concedente", "Granting body"), (t("green, mld €", "green, €bn"), 3), (t("totale, mld €", "total, €bn"), 3), (t("quota green %", "green share %"), 1)], [[body(r["conc"]), r["green_mld"], r["esl_mld"], r["pct_green"]] for r in top]))

    def green_regions():
        code, rows = {v: k for k, v in D.REG.items()}, []
        for r in D.region["green"][:10]:
            tot = D.region["all"].get(code.get(region(r["regione"])))
            rows.append([region(r["regione"], en), r["green_mld"], tot, r["green_mld"] / tot * 100 if tot else 0.0])
        data = [{"l": n, "v": v, "n": s, "c": green_c, "tip": [t(f"{L.pct(s)} degli aiuti della regione", f"{L.pct(s)} of the region’s aid")]} for n, v, _, s in rows]
        return B.figure("green-regioni", t("Aiuti green per regione", "Green aid by region"), B.ranked(data, 1, unit, head=eur, head2="%"),
                        t("Prime dieci regioni, miliardi di euro. A destra, la quota green dei loro aiuti", "Top ten regions, billions of euro. On the right, the green share of their aid"),
                        note=t("Regione indicata nel registro. Sono escluse le concessioni attribuite a più regioni.", "Region recorded in the register. Awards assigned to several regions are left out."),
                        table=([t("Regione", "Region"), (t("green, mld €", "green, €bn"), 3), (t("totale, mld €", "total, €bn"), 3), (t("quota green %", "green share %"), 1)], rows))

    # ── the ten largest schemes ──
    goal = D.J("obiettivi.json")["top_misure"]
    crisis, energy = {m["car"] for m in goal["CRISIS_RESPONSE"]}, {m["car"] for m in goal["ENVIRONMENT"]} | set(D.overrides)
    kind = lambda r: red if r["car"] in crisis else green_c if r["car"] in energy else other
    schemes = sorted(D.misure.values(), key=lambda r: -r["esl_mld"])[:10]
    n_crisis, n_energy = (sum(kind(r) == c for r in schemes) for c in (red, green_c))
    claim({r["car"] for r in schemes if kind(r) == green_c} == {"24991", "12527"}, "Due delle dieci misure riguardano l’energia: il biometano del PNRR e il mercato della capacità")
    scheme_nums = dict(total=sum(r["esl_mld"] for r in schemes), crisis=WORDS[en][n_crisis], energy=WORDS[en][n_energy])

    def scheme_list():
        name = lambda r: pick(MEASURES, r["car"], en) if r["car"] in MEASURES else r["titolo"][:60].strip()
        share = lambda r: r["esl_mld"] / D.tot * 100
        rows = [{"l": name(r), "small": r["car"], "v": r["esl_mld"], "c": kind(r), "tip": [t(f"{L.pct(share(r), 1)} degli aiuti", f"{L.pct(share(r), 1)} of aid"), t(f"{L.num(r['n'])} concessioni", f"{L.num(r['n'])} awards"), f"CAR {r['car']}" + (f", {CASES[r['car']]}" if r["car"] in CASES else "")]} for r in schemes]
        key = [(red, t("Risposta alle crisi, COVID e Ucraina (TCTF)", "Crisis response, COVID and Ukraine (TCTF)")), (green_c, t("Ambiente ed energia", "Environment and energy"))]
        return B.figure("misure", t("Le prime dieci misure del registro", "The register’s top ten schemes"), B.ranked(rows, 1, unit, lw=360),
                        t("Miliardi di euro. Accanto al nome, il codice CAR", "Billions of euro. Next to the name, the CAR code"), key=key + ([(other, t("Altri obiettivi", "Other objectives"))] if n_crisis + n_energy < len(schemes) else []),
                        table=([t("Misura", "Scheme"), "CAR", t("caso UE", "EU case"), (eur, 2), (t("quota %", "share %"), 1), t("concessioni", "awards")], [[name(r), r["car"], CASES.get(r["car"], ""), r["esl_mld"], share(r), r["n"]] for r in schemes]))

    # ── digital ──
    parts = sorted(([t(*names), "–".join([codes[0]] + [c[2:] for c in codes[1:]])] + [sum(division[c][k] for c in codes if c in division) for k in ("esl_mld", "n")] for codes, names in DIVISIONS), key=lambda r: -r[2])
    parts.append([t("Altre divisioni", "Other divisions"), "", round(digital - sum(p[2] for p in parts), 4), None])
    media, net = D.sect["ICT/Media"], D.rankings["digital"][:3]
    digital_nums = dict(total=digital, share=digital / D.tot * 100, crisis=media["crisis"] / media["esl"] * 100, names=[nice(r["denom"], r["cf"]) for r in net], net=sum(r["esl_mld"] for r in net))

    def digital_facts():
        first = parts[0]
        return B.facts([
            (t("Aiuti nel perimetro", "Aid in the scope"), L.mld(digital), t(f"{L.pct(digital_nums['share'], 1)} dell’ESL totale", f"{L.pct(digital_nums['share'], 1)} of total GGE")),
            (t("Prima divisione, ", "Top division, ") + first[0][0].lower() + first[0][1:], L.mld(first[2]), f"ATECO {first[1]}: " + ", ".join(digital_nums["names"])),
            (t("Primo beneficiario, ", "Top beneficiary, ") + digital_nums["names"][0], L.mld(net[0]["esl_mld"]), t("per la banda ultra larga", "for ultra-fast broadband"))])

    def digital_programmes():
        rows = [[t(a, b), t(c, d), [x for x in cars if D.scheme(x, "one of the main digital programmes")]] for a, b, c, d, cars in PROGRAMMES]
        rows = sorted((r + [sum(D.misure[x]["esl_mld"] for x in r[2])] for r in rows), key=lambda r: -r[3])
        li = "".join(f'<li><b>{esc(n)}</b><span>{esc(text)}</span><b>{L.mld(v) if v else t("assente", "none")}</b></li>' for n, text, _, v in rows)
        return B.figure("digitale-programmi", t("I programmi principali", "The main programmes"), f'<ul class="defs">{li}</ul>', t("Importo dell’intera misura nel registro, anche a imprese di altri settori", "Amount of the whole scheme in the register, including awards to firms in other sectors"),
                        note=t(f"Sono conteggiate solo le {len(D.misure)} misure maggiori del registro. Le misure fiscali generali, come i crediti 4.0 e 5.0 per gli investimenti, non sono aiuti di Stato, e il registro non le contiene.",
                               f"Only the register’s {len(D.misure)} largest schemes are counted. General tax measures, such as the 4.0 and 5.0 investment credits, are not State aid, and the register does not hold them."),
                        table=([t("Programma", "Programme"), t("Descrizione", "Description"), "CAR", (eur, 2)], [[n, text, " ".join(cars), v or None] for n, text, cars, v in rows]))

    def digital_divisions():
        rows = [{"l": name, "small": c, "v": v, "c": digital_c if c else s3, "tip": [t(f"{L.num(n)} concessioni", f"{L.num(n)} awards")] if n else None} for name, c, v, n in parts]
        return B.figure("digitale-ateco", t("Le divisioni ATECO nel perimetro", "The ATECO divisions in the scope"), B.ranked(rows, 1, unit, share=digital, head=eur, lw=280), t("Miliardi di euro e quota del perimetro digitale", "Billions of euro and share of the digital scope"),
                        note=t(f"Le altre divisioni comprendono le concessioni con un settore secondario nel perimetro o con un obiettivo che cita digitale, industria 4.0, transizione 5.0, intelligenza artificiale, banda larga, cloud o ICT. Ci sono anche {L.mld(OPEN_FIBER_F42)} a Open Fiber, registrati sotto l’ingegneria civile (F.42) e non sotto le telecomunicazioni.",
                               f"Other divisions cover awards with a secondary sector in the scope, or an objective that mentions digital, industry 4.0, transition 5.0, artificial intelligence, broadband, cloud or ICT. They also include {L.mld(OPEN_FIBER_F42)} to Open Fiber, recorded under civil engineering (F.42) rather than telecommunications."),
                        table=([t("Divisione", "Division"), "ATECO", (eur, 2), (t("quota %", "share %"), 1), t("concessioni", "awards")], [[name, c, v, v / digital * 100, n] for name, c, v, n in parts]))

    def digital_months():
        by = {r["mese"]: r["esl_mld"] or 0 for r in D.digital_m}
        tim = next(r["esl_mld"] for r in D.J("sace.json")["top_bene"] if r["cf"] == TIM)

        def note(m, side, line, short):
            return {"m": m, "side": side, "dx": 18, "dy": 14, "t": t(f"{L.num(by[m], 1)} miliardi {at(m)}", f"€{L.num(by[m], 1)} billion {at(m, True)}"), "l": [line], "s": short}
        notes = [note(PEAK_COVID, "left", t("garanzie COVID sui prestiti bancari", "COVID guarantees on bank loans"), "COVID"),
                 note(PEAK_TIM, "left", t(f"di cui {L.num(tim, 1)} di garanzia SACE a TIM", f"of which €{L.num(tim, 1)} billion is SACE’s guarantee to TIM"), t("SACE per TIM", "SACE for TIM")),
                 note(PEAK_NETWORKS, "right", t("piani Italia a 1 Giga e Italia 5G", "Italia a 1 Giga and Italia 5G plans"), t("1 Giga e 5G", "1 Giga and 5G"))]
        spec = {"from": D.months[0], "series": [{"k": "d", "label": t("digitale", "digital"), "c": digital_c}], "v": {"d": [by[m] for m in D.months]}, "notes": notes}
        return B.figure("digitale-mesi", t("Aiuti al digitale, mese per mese", "Digital aid, month by month"),
                        B.chart("months", spec, h=400, hm=300, label=t("Aiuti per mese nel perimetro digitale, in miliardi di euro", "Aid by month in the digital scope, in billions of euro")),
                        t(f"Miliardi di euro, {D.span[0]}", f"Billions of euro, {D.span[1]}"), note=D.cut[en], table=([t("Mese", "Month"), (eur, 3)], [[m, float(by[m])] for m in D.all_months]))

    def digital_top():
        code = bene("ateco")
        top = [[nice(r["denom"], r["cf"]), code.get(r["cf"], ""), r["esl_mld"]] for r in D.rankings["digital"][:15]]
        return B.figure("digitale-beneficiari", t("I maggiori beneficiari degli aiuti digitali", "The largest beneficiaries of digital aid"), B.ranked([{"l": n, "small": c, "v": v, "c": digital_c} for n, c, v in top], 2, unit),
                        t("Primi quindici, miliardi di euro. J.61 telecomunicazioni, J.59 audiovisivo, M.72 ricerca", "Top fifteen, billions of euro. J.61 telecommunications, J.59 film and TV, M.72 research"),
                        table=([t("Beneficiario", "Beneficiary"), "ATECO", (eur, 3)], top))

    return dict(twin_rulers=twin_rulers, green_nums=green_nums, green_facts=green_facts, green_months=green_months, green_top=green_top, green_bodies=green_bodies, green_regions=green_regions, scheme_nums=scheme_nums, scheme_list=scheme_list,
                digital_nums=digital_nums, digital_facts=digital_facts, digital_programmes=digital_programmes, digital_divisions=digital_divisions, digital_months=digital_months, digital_top=digital_top)
