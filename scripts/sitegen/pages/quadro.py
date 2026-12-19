"""Legal framework: the EU rule that authorises each award and the instrument that delivers it."""
from ..engine import abbr
from ..glossary import TERMS
from ..terms import CRISIS, INSTR, INSTR_C, LEGAL, LEGAL_C, pick

# The act behind each legal basis, as the register itself cites it (field DES_REGOLAMENTO)
RULES = {
    "COVID_TF": ("Comunicazione C(2020) 1863", "Communication C(2020) 1863"),
    "UKRAINE_TF": ("Comunicazione C(2022) 1890", "Communication C(2022) 1890"),
    "OTHER_NOTIFIED": ("Notifica caso per caso (Reg. UE 2015/1589), anche per gli IPCEI", "Case-by-case notification (Reg. (EU) 2015/1589), IPCEI included"),
    "GBER": ("Reg. UE 651/2014 e, per {} mld, il precedente Reg. CE 800/2008", "Reg. (EU) 651/2014 and, for €{}bn, its predecessor Reg. (EC) 800/2008"),
    "DE_MINIMIS": ("Reg. UE 1407/2013 e 2023/2831", "Reg. (EU) 1407/2013 and 2023/2831"),
    "SIEG": ("Decisione 2012/21/UE", "Decision 2012/21/EU"),
}
WHAT = {                                # what the register files under an instrument, when the label alone can mislead
    "GRANT": ("Contributi in conto capitale e in conto interessi", "Capital grants and interest subsidies"),
    "TAX_CREDIT": ("Comprende gli sgravi contributivi e quelli in bolletta", "Includes relief on social contributions and on energy bills"),
    "LOAN": ("Prestiti agevolati e anticipi rimborsabili", "Soft loans and repayable advances"),
}


def sigla(L, k):
    """An acronym that shows its definition, taken from the glossary."""
    it, it_long, en, en_long = TERMS[k]
    return abbr(L.t(it, en), L.t(it_long, en_long))


def il_pct(L, x, d=0, art="il"):
    return L.il_pct(x, d, art)


def figures(D, L, B):
    t, en = L.t, L.en
    rules = {**RULES, "GBER": tuple(x.format(L.num(D.old_gber, 1)) for x in RULES["GBER"])}
    unit, eur = t("mld", "bn"), t("mld €", "€bn")
    tone = INSTR_C
    by_size = lambda d: sorted(d, key=lambda k: -d[k])
    crisis_rules = sum(v for k, v in D.legal.items() if k in CRISIS) / D.tot * 100

    def tips(k, v, n, what):
        """Tooltip of a ranked row: share, number of awards, what it is."""
        share = L.pct(v[k] / D.tot * 100, 1)
        return [t(f"{share} degli aiuti", f"{share} of aid"), t(f"{L.num(n[k])} concessioni", f"{L.num(n[k])} awards")] + ([pick(what, k, en)] if k in what else [])

    def instr_ruler():
        parts = [(tone[k], lab, D.instr[k]) for k, lab in (("GRANT", t("sovvenzioni", "direct grants")), ("GUARANTEE", t("garanzie", "guarantees")), ("TAX_CREDIT", t("crediti d’imposta", "tax credits")))]
        return B.ruler(D.tot, parts, t("prestiti e finanziamento del rischio", "loans and risk finance"))

    def legal_list():
        keys = by_size(D.legal)
        rows = [{"l": pick(LEGAL, k, en), "v": D.legal[k], "c": LEGAL_C[k], "tip": tips(k, D.legal, D.legal_n, rules)} for k in keys]
        return B.figure("basi-giuridiche", t("Aiuti per base giuridica", "Aid by legal basis"), B.ranked(rows, 1, unit, share=D.tot, head=eur, lw=336),
                        t("In rosso chiaro i quadri temporanei per il COVID-19 e per l’Ucraina", "The COVID-19 and Ukraine temporary frameworks are in light red"),
                        note=t("I dati riportano anche il numero di concessioni, contate una volta per componente: la somma supera il totale del registro.",
                               "The data also give the number of awards, counted once per component: the sum exceeds the register’s total."),
                        table=([t("Base giuridica", "Legal basis"), t("Riferimento", "Reference"), (eur, 2), (t("quota %", "share %"), 1), t("concessioni", "awards")],
                               [[pick(LEGAL, k, en), pick(rules, k, en), D.legal[k], D.legal[k] / D.tot * 100, D.legal_n[k]] for k in keys]))

    def instr_list():
        keys = by_size(D.instr)
        rows = [{"l": pick(INSTR, k, en), "v": D.instr[k], "c": tone[k], "tip": tips(k, D.instr, D.instr_n, WHAT)} for k in keys]
        covid = sum(r["esl_mld"] for r in D.J("instrument.json")["cross"] if r["legal"] == "COVID_TF" and r["instr"] == "RISK_FINANCE") / D.instr["RISK_FINANCE"] * 100
        return B.figure("strumenti", t("Aiuti per strumento", "Aid by instrument"), B.ranked(rows, 1, unit, share=D.tot, head=eur, lw=280),
                        t("Miliardi di euro e quota del totale", "Billions of euro and share of the total"),
                        note=t(f"Il finanziamento del rischio è per {il_pct(L, covid)} aiuto COVID: il registro vi classifica contributi a fondo perduto dell’Agenzia delle Entrate.",
                               f"{L.pct(covid)} of risk finance is COVID aid: the register includes the Revenue Agency’s non-repayable grants under this heading."),
                        table=([t("Strumento", "Instrument"), (eur, 2), (t("quota %", "share %"), 1), t("concessioni", "awards")],
                               [[pick(INSTR, k, en), D.instr[k], D.instr[k] / D.tot * 100, D.instr_n[k]] for k in keys]))

    def instr_years():
        keys, ys = [k for k in INSTR_C if k in D.instr], D.years          # an order in which neighbouring colours stay apart
        v = {k: [D.instr_year[y].get(k, 0) for y in ys] for k in keys}
        tot = [sum(v[k][i] for k in keys) for i in range(len(ys))]
        gdp = [x / D.GDP[y] * 100 if y in D.GDP else None for x, y in zip(tot, ys)]
        cap = lambda g: ("<" + L.num(.1, 1) if g < .05 else L.num(g, 1)) + t("% PIL", "% GDP")
        spec = {"years": ys, "partial": D.PARTIAL, "v": v, "series": [{"k": k, "label": pick(INSTR, k, en), "c": tone[k]} for k in keys], "cap2": [None if g is None else cap(g) for g in gdp]}
        return B.figure("strumenti-anni", t("Gli strumenti, anno per anno", "The instruments, year by year"),
                        B.chart("years", spec, h=400, hm=300, label=t("Colonne per anno, divise per strumento", "Columns by year, split by instrument")),
                        t('Miliardi di euro<span class="wide-only"> e quota sul PIL</span>', 'Billions of euro<span class="wide-only"> and share of GDP</span>'), key=[(tone[k], pick(INSTR, k, en)) for k in keys],
                        note=t("Il 2016 parte da maggio e il registro è operativo solo da agosto 2017: le prime due colonne ne misurano l’avvio, non il livello degli aiuti. ", "2016 starts in May and the register has been in operation only since August 2017: the first two columns measure its start, not the level of aid. ")
                        + (t(f"Il {D.PARTIAL} si ferma {D.last[0]} e non ha ancora un PIL. ", f"{D.PARTIAL} stops at {D.last[1]} and has no GDP figure yet. ") if D.PARTIAL else "")
                        + "".join(t(f"Il PIL del {y} non è ancora pubblicato. ", f"GDP for {y} has not been published yet. ") for y in D.no_gdp if y != D.PARTIAL)
                        + t(f"Le colonne comprendono due probabili errori di inserimento: {L.num(D.vercelli, 2)} mld nelle sovvenzioni del 2021 (Vercelli srl) e {L.num(D.barma, 2)} nei crediti d’imposta del 2025 (BAR.MA snc). ",
                            f"The columns include two likely data-entry errors: €{L.num(D.vercelli, 2)}bn in the 2021 direct grants (Vercelli srl) and €{L.num(D.barma, 2)}bn in the 2025 tax credits (BAR.MA snc). ")
                        + t(f"Nel {D.bio_year} le sovvenzioni comprendono {L.mld(D.bio_in_year)} di biometano del PNRR: gli importi indicano 15 anni di tariffa registrati insieme. L’anno è quello della data nel registro: {L.mld(D.legal_year['2024']['COVID_TF'])} di aiuti COVID risultano nel 2024. PIL nominale: Eurostat, {D.gdp_source[0]}",
                            f"In {D.bio_year} direct grants include {L.mld(D.bio_in_year)} of Recovery Plan biomethane: the amounts indicate 15 years of tariff booked at once. Years are those of the dates in the register: {L.mld(D.legal_year['2024']['COVID_TF'])} of COVID aid is dated 2024. Nominal GDP: Eurostat, {D.gdp_source[1]}")
                        + t('<span class="narrow">; le quote sono nella tabella dei dati</span>.', '<span class="narrow">; the shares are in the data table</span>.'),
                        table=([t("Strumento", "Instrument")] + [(y, 2) for y in ys],
                               [[pick(INSTR, k, en)] + [float(x) for x in v[k]] for k in keys] + [[t("Totale", "Total")] + [float(x) for x in tot], [t("% del PIL", "% of GDP")] + gdp]))

    return dict(sigla=lambda k: sigla(L, k), il_pct=lambda x, d=0, art="il": il_pct(L, x, d, art), crisis_rules=crisis_rules,
                instr_ruler=instr_ruler, legal_list=legal_list, instr_list=instr_list, instr_years=instr_years)
