"""Innovation: the firms that receive aid, matched with their patents (D.inn)."""
import re

from ..data import province
from ..engine import claim, esc, word
from ..names import nice
from ..terms import TECH, sector

# PATSTAT edition, from README.md ("Fonti di arricchimento"): it is in no data file.
EDITION = ("primavera 2026", "Spring 2026")
# Thresholds quoted in the captions. Those of the rankings are applied in build_innovation_data.py;
# GAP_* and SOE_MIN are applied here, with the rule of the old build_innovation_page.py.
GREEN_MIN, SECTOR_MIN, COLLAB_MIN, COLLAB_SHARE_MIN, COLLAB_SHARE_N = 100, 500, 10, 25, 5
GAP_MIN, GAP_TOP, GAP_BOTTOM, SOE_MIN = 0.8, 13, 11, 2
UNIVERSITY = re.compile(r"UNIVERSIT|POLITECNIC", re.I)
# Patents that cannot be the beneficiary's own, checked one by one in December 2026: two builders, a shop, a resistor maker and others with
# hundreds of families, a university with more than Politecnico di Milano, a winery called Ferrari, a machine-tool maker called FPT, a
# consultancy that bears the name of the old Lepetit group, an affiliate of IBSA with ten times the families of the whole group.
# Orbis gives them somebody else's. Compared ignoring punctuation.
DOUBTFUL = ("PIAGGIO S.R.L.", "MEFINA", "COGEMA", "A.G. F.LLI ROBERTO", "SIR S.P.A.", "S.I.R. S.R.L.", "UNIVERSITA' DEGLI STUDI DI BARI",
            "FERRARI F.LLI LUNELLI", "FPT INDUSTRIE", "CAMPAGNOLO", "LEPETIT", "IBSA FARMACEUTICI")
letters = lambda s: re.sub(r"\W", "", s).upper()
# From beneficiari_top.json, firms_bvdid.csv and patstat_firm_metrics.csv, December 2026. Among the 5,000 largest beneficiaries, the share
# of green aid and of all aid that goes to firms with a green family, %, then the same without Enel. And the share of families
# filed with public research among beneficiaries that are not universities, hospitals or public bodies, %.
HOLDERS = dict(green=15.3, all=24.2, green_but_enel=8.4, all_but_enel=17.5)
FIRMS_WITH_RESEARCH = 0.7
UNSEEN = {"ITG2H": "Sud Sardegna"}          # on the map, but Orbis has no firm under this code


def figures(D, L, B):
    t, en = L.t, L.en
    ink, s3, s4, s5, uni_c, green_c, fossil_c = (f"var(--{c})" for c in ("s1", "s3", "s4", "s5", "violet", "green", "orange"))
    inn, M, P, S = D.inn, D.inn["meta"], D.inn["meta"]["pat"], D.inn["soe"]
    fam, share, of100 = t("famiglie", "families"), t("quota, %", "share, %"), t("famiglie su 100", "families in 100")
    prov = lambda r: province(r["prov"], en)
    mln = lambda x: f"€{L.num(x, 1)}m" if en else f"{L.num(x, 1)}\u00a0mln"
    whole = lambda x: "<1" if x < .5 else L.num(x)
    received = lambda x: t(f"Aiuto ricevuto: {mln(x)} €", f"Aid received: {mln(x)}") if x >= .05 else t("Aiuto ricevuto: meno di 0,1 mln €", "Aid received: under €0.1m")

    def il(x, d=1):
        """Italian article and percentage: il 4,4%, l’1,6%, lo 0,8%."""
        n = int(float(f"{x:.{d}f}"))
        return ("lo " if n == 0 else "l’" if n in (1, 8, 11) or 80 <= n < 90 else "il ") + L.pct(x, d)

    def prep(p, x, d=1):
        """The same after a preposition: dal 2,4%, all’8,9%, allo 0,7%."""
        s = il(x, d)
        for a, b in (("il ", "l "), ("lo ", "llo "), ("l’", "ll’")):
            if s.startswith(a):
                return p + b + s[len(a):]

    def listed(items):
        last = ", and " if any(" and " in x for x in items) else t(" e ", " and ")
        return ", ".join(items[:-1]) + (last if len(items) > 1 else "") + items[-1]

    def firm(r):                            # with an asterisk where the patents cannot be its own
        return nice(r["nm"]) + (" *" if letters(r["nm"]).startswith(tuple(map(letters, DOUBTFUL))) else "")

    town = lambda s: s.replace("Monza e Brianza", "Monza-Brianza").replace("Monza and Brianza", "Monza-Brianza")          # as written in running text

    def ranked(rows, second, *a, **kw):
        """B.ranked with ready-made strings in the second column, where the helper prints whole numbers."""
        it = iter(second)
        return re.sub(r'<span class="p">[^<]*</span>', lambda _: f'<span class="p">{next(it)}</span>', B.ranked([{**r, "n": 0} for r in rows], *a, **kw))

    def split(parts, alt):
        """One whole cut to scale. parts: [(colour, percent)]; the last one takes what is left."""
        bars = "".join(f'<i style="width:{v:.3f}%;background:{c}"></i>' for c, v in parts[:-1]) + f'<i style="flex:1;background:{parts[-1][0]}"></i>'
        return f'<div class="split" role="img" aria-label="{esc(alt)}">{bars}</div>'

    # ── how much ────────────────────────────────────────────────────────────
    rest = M["tot_esl_mld"] - M["pat_esl_mld"]
    firm_pct, aid_pct = M["n_pat_firms"] / M["n_firms"] * 100, M["pat_esl_mld"] / M["tot_esl_mld"] * 100

    def inn_ruler():
        return B.ruler(D.tot, [(ink, t("imprese che brevettano", "firms that patent"), M["pat_esl_mld"]), (s4, t("altre imprese abbinate", "other matched firms"), rest)],
                       t("beneficiari non abbinati e ditte individuali", "unmatched beneficiaries and sole traders"))

    def inn_facts():
        return B.facts([
            (t("Famiglie brevettuali distinte", "Distinct patent families"), L.num(P["n_fam"])),
            (t("Legami tra imprese e famiglie", "Links between firms and families"), L.num(M["fam_links"]), t("alcune famiglie hanno più titolari", "some families have several owners"))])

    def inn_split():
        n = lambda x: L.mln(x / 1e6, 2)
        rows = [(t("Imprese abbinate", "Matched firms"), firm_pct, t(f"{L.num(M['n_pat_firms'])} su {n(M['n_firms'])}", f"{L.num(M['n_pat_firms'])} of {n(M['n_firms'])}")),
                (t("I loro aiuti", "Their aid"), aid_pct, t(f"{L.mld(M['pat_esl_mld'])} su {L.num(M['tot_esl_mld'], 1)}", f"{L.mld(M['pat_esl_mld'])} of {L.mld(M['tot_esl_mld'])}"))]
        body = "".join(f'<div><div class="key" style="margin-bottom:8px"><span>{lab}</span><span><b>{L.pct(v, 1)}</b> {n}</span></div>{split([(ink, v), (s4, 0)], f"{lab}: {L.pct(v, 1)}")}</div>' for lab, v, n in rows)
        return B.figure("brevetti-peso", t("Il peso delle imprese che brevettano", "The weight of firms that patent"), f'<div style="display:grid;gap:24px">{body}</div>',
                        t("Quota delle imprese abbinate a Orbis e quota dei loro aiuti", "Share of the firms matched in Orbis and share of their aid"),
                        key=[(ink, t("Con almeno un brevetto", "With at least one patent")), (s4, t("Altre imprese", "Other firms"))],
                        table=([t("Misura", "Measure"), (t("con brevetti", "with patents"), 1), (t("altre", "others"), 1), (t("con brevetti, %", "with patents, %"), 2)],
                               [[t("Imprese", "Firms"), M["n_pat_firms"], M["n_firms"] - M["n_pat_firms"], firm_pct], [t("Aiuto, mld €", "Aid, €bn"), float(M["pat_esl_mld"]), round(rest, 1), aid_pct]]))

    namesakes = t("* Abbinamento dubbio: il numero di brevetti non è plausibile per questo beneficiario e probabilmente appartiene a un’omonima o a un altro ente.",
                  "* Doubtful match: the number of patents is not plausible for this beneficiary and probably belongs to a namesake or another body.")

    # ── who ─────────────────────────────────────────────────────────────────
    top20 = inn["top_firms"][:20]
    top, top_name = top20[0], nice(top20[0]["nm"])
    is_uni = lambda r: bool(UNIVERSITY.search(r["nm"]))
    rank = next((i for i, r in enumerate(D.top, 1) if r.name == top_name), 99)
    among = next((n for n in (10, 20, 60) if rank <= n), 0)

    def inn_top_facts():
        uni = [r["esl"] for r in top20 if is_uni(r)]
        return B.facts([
            (t(f"Prima per brevetti, {top_name}", f"Most patents, {top_name}"), L.num(top["fam"]), t(f"famiglie, {il(top['fam'] / P['n_fam'] * 100)} di tutte", f"families, {L.pct(top['fam'] / P['n_fam'] * 100, 1)} of the total")),
            (t("Università e politecnici nei primi venti", "Universities in the top twenty"), str(len(uni)), t(f"una con abbinamento dubbio; aiuti da {L.num(min(uni), 1)} a {mln(max(uni))} di euro ciascuno", f"one a doubtful match; aid from {mln(min(uni))} to {mln(max(uni))} each"))])

    def inn_top():
        rows = [{"l": firm(r), "v": r["fam"], "c": uni_c if is_uni(r) else ink,
                 "tip": [received(r["esl"]), f"{prov(r)}, ATECO {r['ateco']}"]} for r in top20]
        return B.figure("brevetti-top20", t("I venti beneficiari con più famiglie brevettuali", "The twenty beneficiaries with the most patent families"),
                        ranked(rows, [whole(r["esl"]) for r in top20], 0, fam, head=fam, head2=t("mln €", "€m")), t("Famiglie brevettuali e, a destra, aiuto ricevuto in milioni di euro", "Patent families and, on the right, aid received in millions of euro"),
                        key=[(ink, t("Imprese", "Firms")), (uni_c, t("Università e politecnici", "Universities"))],
                        note=namesakes,
                        table=([t("Beneficiario", "Beneficiary"), t("Provincia", "Province"), "ATECO", fam, (t("aiuto, mln €", "aid, €m"), 1), (t("domande per famiglia", "applications per family"), 1)],
                               [[firm(r), prov(r), r["ateco"], r["fam"], float(r["esl"]), float(r["sz"])] for r in top20]))

    # ── sector gap ──────────────────────────────────────────────────────────
    diff = lambda s: s["ps"] - s["as"]
    by_gap = sorted((s for s in inn["sectors"] if max(s["as"], s["ps"]) >= GAP_MIN), key=lambda s: -diff(s))
    gap = by_gap[:GAP_TOP] + by_gap[-GAP_BOTTOM:] if len(by_gap) > GAP_TOP + GAP_BOTTOM else by_gap
    low = lambda s: sector(s["lab"], en).lower()

    def inn_gap():
        rows = [{"l": sector(s["lab"], en), "code": s["code"], "a": s["as"], "b": s["ps"],
                 "tip": [t(f"{L.mld(s['esl'])} di aiuti, {L.num(s['fam'])} famiglie", f"{L.mld(s['esl'])} of aid, {L.num(s['fam'])} families")]} for s in gap]
        la, lb = t("Quota degli aiuti", "Share of aid"), t("Quota dei brevetti", "Share of patents")
        li = "".join(f'<li><span class="l" title="{esc(r["l"])}">{esc(r["l"])}<small>{r["code"]}</small></span><span class="v">{"+" if r["b"] >= r["a"] else "−"}{L.num(abs(r["b"] - r["a"]), 1)}</span></li>' for r in rows)
        # the markup of B.ranked, with the gap chart in the bar column; its scale is printed in the head row
        body = (f'<div class="rank" style="--rows:{len(rows)};--lw:288px;--vw:56px"><div class="rank-head" style="display:grid"><span style="grid-column:3">{t("punti", "points")}</span></div><ol>{li}</ol>'
                + B.chart("gap", {"rows": rows, "la": la, "lb": lb}, cls="rank-bars") + "</div>")
        return B.figure("scarto-settori", t("Quota degli aiuti e quota dei brevetti, per settore", "Share of aid and share of patents, by sector"), body,
                        t("Percentuali sul totale abbinato, scala lineare. A destra lo scarto in punti percentuali", "Percentages of the matched total, linear scale. On the right, the gap in percentage points"),
                        key=[("var(--sheet);border:2px solid var(--s0);border-radius:50%", la), ("var(--s0);border-radius:50%", lb)],
                        note=t(f"Settori ATECO con almeno lo {L.pct(GAP_MIN, 1)} degli aiuti o dei brevetti: i {GAP_TOP} con lo scarto più favorevole ai brevetti e gli {GAP_BOTTOM} con lo scarto più favorevole agli aiuti. La tabella dei dati ne ha {len(inn['sectors'])}.",
                               f"ATECO sectors with at least {L.pct(GAP_MIN, 1)} of aid or patents: the {GAP_TOP} where the gap most favours patents and the {GAP_BOTTOM} where it most favours aid. The data table has {len(inn['sectors'])}."),
                        table=([t("Settore", "Sector"), "ATECO", (t("aiuti, %", "aid, %"), 2), (t("brevetti, %", "patents, %"), 2), (t("scarto, punti", "gap, points"), 2), (t("aiuti, mld €", "aid, €bn"), 2), fam],
                               [[sector(s["lab"], en), s["code"], float(s["as"]), float(s["ps"]), diff(s), float(s["esl"]), s["fam"]] for s in sorted(inn["sectors"], key=lambda s: -diff(s))]))

    # ── where ───────────────────────────────────────────────────────────────
    N = {k: {**v, "nm": province(v["nm"], en), "per": v["fam"] / v["nf"] * 1000} for k, v in inn["nuts3"].items()}
    order = sorted(N, key=lambda k: -N[k]["fam"])
    by_aid = sorted((r for r in D.nuts3 if not r["nuts3"].startswith("N/D")), key=lambda r: -r["esl_mld"])
    rome = [r["nuts3"].split(" - ")[0] for r in by_aid].index("ITI43") + 1

    def inn_map():
        have = {k: v for k, v in N.items() if v["fam"]}
        tips = {"fam": {k: t(f"{L.num(v['pf'])} imprese brevettano, {L.num(v['per'])} famiglie ogni 1.000 imprese", f"{L.num(v['pf'])} firms patent, {L.num(v['per'])} families per 1,000 firms") for k, v in have.items()},
                "per": {k: t(f"{L.num(v['fam'])} famiglie, {L.num(v['pf'])} imprese brevettano", f"{L.num(v['fam'])} families, {L.num(v['pf'])} firms patent") for k, v in have.items()}}
        none = {k: t(f"{L.num(v['nf'])} imprese aiutate", f"{L.num(v['nf'])} firms received aid") for k, v in N.items() if not v["fam"]} | {k: t("nessuna impresa abbinata in Orbis", "no firm matched in Orbis") for k in UNSEEN}
        classes = t("Cinque classi con lo stesso numero di province", "Five classes with equal numbers of provinces")
        spec = {"geo": "provinces", "names": {**{k: v["nm"] for k, v in N.items()}, **UNSEEN}, "top": 15, "nodata": t("nessuna famiglia brevettuale", "no patent families"),
                "v": {"fam": {"all": {k: v["fam"] for k, v in have.items()}}, "per": {"all": {k: round(v["per"], 2) for k, v in have.items()}}}, "tip": {k: {"all": {**v, **none}} for k, v in tips.items()},
                "metrics": [{"k": "fam", "label": t("Famiglie", "Families"), "dec": 0, "unit": t("famiglie", "families"), "legend": t("Famiglie brevettuali. ", "Patent families. ") + classes, "list": t("Prime quindici province, famiglie brevettuali", "Top fifteen provinces, patent families")},
                            {"k": "per", "label": t("Ogni 1.000 imprese", "Per 1,000 firms"), "dec": 1, "unit": t("ogni 1.000 imprese", "per 1,000 firms"), "legend": t("Famiglie brevettuali ogni 1.000 imprese aiutate. ", "Patent families per 1,000 firms that received aid. ") + classes,
                             "list": t("Prime quindici province, famiglie ogni 1.000 imprese", "Top fifteen provinces, families per 1,000 firms")}]}
        return B.figure("mappa-brevetti", t("Famiglie brevettuali per provincia", "Patent families by province"), B.chart("map", spec, cls="map-box", h=680),
                        t("Provincia indicata da Orbis. A righe Barletta-Andria-Trani e Sud Sardegna, dove Orbis non colloca quasi nessuna impresa", "Province given by Orbis. Hatched: Barletta-Andria-Trani and Sud Sardegna, where Orbis places almost no firms"), wide=True,
                        table=([t("Provincia", "Province"), fam, t("imprese che brevettano", "firms that patent"), t("imprese aiutate", "firms that received aid"), (t("famiglie ogni 1.000 imprese", "families per 1,000 firms"), 1)],
                               [[N[k]["nm"], N[k]["fam"], N[k]["pf"], N[k]["nf"], N[k]["per"]] for k in order]))

    # ── over time ───────────────────────────────────────────────────────────
    def by_year(id, title, sub, series, label, h, wide=False):
        ys = sorted(series)
        peak = max(ys, key=series.get)
        spec = {"years": ys, "v": {"f": [series[y] for y in ys]}, "series": [{"k": "f", "label": fam, "c": ink}], "caps": "max", "every": 5, "dec": 0, "unit": fam}
        return B.figure(id, title, B.chart("years", spec, h=h, hm=240, label=label), f"{sub}, {ys[0]}–{ys[-1]}", wide=wide,
                        note=t(f"Il calo dopo il {peak} dipende almeno in parte dal ritardo con cui i brevetti sono pubblicati e abbinati: da solo non prova una flessione.",
                               f"The fall after {peak} is at least partly due to the lag with which patents are published and matched: on its own it does not prove a decline."),
                        table=([t("Anno", "Year"), fam], [[y, series[y]] for y in ys]))

    def inn_years():
        return by_year("brevetti-anni", t("Famiglie brevettuali per anno di primo deposito", "Patent families by year of first filing"), t("Solo imprese che hanno ricevuto aiuti di Stato", "Only firms that received State aid"), inn["by_year"],
                       t("Colonne per anno: famiglie brevettuali dei beneficiari", "Columns by year: patent families of beneficiaries"), 300)

    # ── State holdings ───────────────────────────────────────────────────
    soe = S["entities"]
    # a CPC class without a label of its own is repeated as its name: show the code only
    tech = lambda e: "" if not e["tech"] or e["tech"] == e["cpc"] else TECH.get(e["tech"], e["tech"]) if en else e["tech"]

    group = lambda e: nice(e["grp"]).replace("ENI", "Eni")
    # the amounts stored with the patents are older than the register's: take these, matching by name
    plain = lambda s: re.sub(r"\W", "", s).lower()
    current = {plain(nice(r["denom"], r["cf"])): r["esl_mld"] for r in D.soe_list}
    aid = lambda e: current.get(plain(nice(e["nm"])), e["esl"])

    def inn_soe():
        big = [e for e in soe if e["fam"] >= SOE_MIN]
        rows = [{"l": nice(e["nm"]), "small": tech(e), "v": e["fam"], "tip": ([t(f"Sottoclasse CPC {e['cpc']}", f"CPC subclass {e['cpc']}")] if e["cpc"] else [])
                 + [t(f"Gruppo {group(e)}", f"{group(e)} group"), received(aid(e) * 1000)]} for e in big]
        return B.figure("brevetti-stato", t("Le partecipate pubbliche con più famiglie brevettuali", "The State holdings with the most patent families"), B.ranked(rows, 0, fam, lw=340),
                        t("Accanto al nome, dove disponibile, la tecnologia principale: la sottoclasse CPC più frequente, escluse quelle generiche", "Next to the name, where available, the main technology: the most frequent CPC subclass, leaving out generic ones"),
                        note=t(f"Altre {len(soe) - len(big)} società hanno una sola famiglia ciascuna: sono nella tabella dei dati.", f"Another {len(soe) - len(big)} companies have a single family each: they are in the data table."),
                        table=([t("Società", "Company"), t("Gruppo", "Group"), t("Tecnologia principale", "Main technology"), "CPC", fam, (t("aiuti, mld €", "aid, €bn"), 4)],
                               [[nice(e["nm"]), group(e), tech(e), e["cpc"] or "", e["fam"], float(aid(e))] for e in soe]))

    def inn_soe_years():
        return by_year("brevetti-stato-anni", t("I brevetti delle partecipate pubbliche, per anno di primo deposito", "Patents of State holdings, by year of first filing"), t("Famiglie brevettuali", "Patent families"), S["by_year"],
                       t("Colonne per anno: famiglie brevettuali delle partecipate pubbliche", "Columns by year: patent families of State holdings"), 260, wide=True)

    # ── green ───────────────────────────────────────────────────────────────
    G = inn["green_year"]

    def period(k, a, b=9999):
        rows = [r for r in G if a <= r["y"] <= b]
        return sum(r[k] for r in rows) / sum(r["fam"] for r in rows) * 100

    def inn_green_facts():
        return B.facts([
            (t("Famiglie verdi", "Green families"), L.pct(P["green_pct"], 1), t(f"{L.num(P['green'])} su {L.num(P['n_fam'])}, di cui {L.num(P['iea'])} nella guida IEA", f"{L.num(P['green'])} of {L.num(P['n_fam'])}, {L.num(P['iea'])} of them in the IEA guide")),
            (t("Famiglie fossili", "Fossil families"), L.pct(P["dirty_pct"], 1), t(f"{L.num(P['dirty'])} famiglie", f"{L.num(P['dirty'])} families")),
            (t("Verdi per ogni fossile", "Green families per fossil one"), L.num(P["green"] / P["dirty"], 1), t(f"{L.num(P['adapt'])} famiglie di adattamento al clima sono contate a parte", f"{L.num(P['adapt'])} climate adaptation families are counted separately"))])

    def inn_green_years():
        last = max(G, key=lambda r: r["fam"])["y"]
        pc = lambda k: [round(r[k] / r["fam"] * 100, 2) for r in G]
        spec = {"years": [r["y"] for r in G], "series": [{"k": "gr", "label": t("verdi", "green"), "c": green_c}, {"k": "dy", "label": t("fossili", "fossil"), "c": fossil_c}], "v": {"gr": pc("gr"), "dy": pc("dy")}, "solidTo": last,
                "tip": [[t(f"{L.num(r['gr'])} verdi e {L.num(r['dy'])} fossili su {L.num(r['fam'])} famiglie", f"{L.num(r['gr'])} green and {L.num(r['dy'])} fossil of {L.num(r['fam'])} families")] for r in G]}
        return B.figure("verdi-anni", t("Quota verde e quota fossile nel tempo", "Green and fossil shares over time"), B.chart("lines", spec, h=360, hm=260, label=t("Due linee: quota di famiglie verdi e fossili per anno", "Two lines: share of green and fossil families by year")),
                        t("Percentuale delle famiglie depositate in ciascun anno, per anno di primo deposito", "Percentage of the families filed in each year, by year of first filing"), key=[(green_c, t("Verdi", "Green")), (fossil_c, t("Fossili", "Fossil"))],
                        note=t(f"Dopo il {last} le linee sono tratteggiate: per il ritardo di pubblicazione le quote poggiano su meno famiglie.", f"After {last} the lines are dashed: because of the publication lag, the shares rest on fewer families."),
                        table=([t("Anno", "Year"), fam, t("verdi", "green"), t("fossili", "fossil"), (t("verdi, %", "green, %"), 1), (t("fossili, %", "fossil, %"), 1)],
                               [[str(r["y"]), r["fam"], r["gr"], r["dy"], r["gr"] / r["fam"] * 100, r["dy"] / r["fam"] * 100] for r in G]))

    def ranking(id, title, sub, rows, k, colour, what, by_share=False, note=""):
        """The same two numbers in either order: how many families, and what share of the firm's own."""
        pc = lambda r: r[k] / r["fam"] * 100
        data = [{"l": firm(r), "v": pc(r) if by_share else r[k], "c": colour,
                 "tip": [t(f"{L.num(r[k])} famiglie su {L.num(r['fam'])}", f"{L.num(r[k])} families of {L.num(r['fam'])}") if by_share else
                         t(f"{il(pc(r))} delle sue {L.num(r['fam'])} famiglie".capitalize(), f"{L.pct(pc(r), 1)} of its {L.num(r['fam'])} families"), f"{prov(r)}, ATECO {r['ateco']}"]} for r in rows]
        if by_share:
            body = ranked(data, [L.num(r[k]) for r in rows], 1, of100, head="%", head2=t("n.", "no."), lw=252)
        else:
            body = ranked(data, [L.pct(pc(r)) for r in rows], 0, what, head=fam, head2=t("quota", "share"), lw=252)
        if any(firm(r).endswith("*") for r in rows):
            note = f"{note} {namesakes}".strip()
        return B.figure(id, title, body, sub, note=note,
                        table=([t("Beneficiario", "Beneficiary"), t("Provincia", "Province"), "ATECO", what, t("famiglie in tutto", "families in all"), (share, 1)], [[firm(r), prov(r), r["ateco"], r[k], r["fam"], pc(r)] for r in rows]))

    green = t("famiglie verdi", "green families")

    def inn_green_n():
        return ranking("verdi-numero", t("Chi deposita più brevetti verdi", "Who files the most green patents"), t("Primi quindici per numero di famiglie verdi. A destra la quota sul portafoglio", "Top fifteen by number of green families. On the right, the share of the portfolio"), inn["green_top"], "gr", green_c, green,
                       note=t("Il numero premia chi ha il portafoglio più grande.", "Numbers favour the largest portfolios."))

    def inn_green_share():
        return ranking("verdi-quota", t("Chi è più specializzato nel verde", "Who is most specialised in green"), t(f"Primi quindici per quota, con almeno {GREEN_MIN} famiglie in tutto. A destra il numero", f"Top fifteen by share, with at least {GREEN_MIN} families in all. On the right, the number"), inn["green_int"], "gr", green_c, green, True)

    def inn_green_sectors():
        rows = [{"l": sector(s["lab"], en), "small": s["code"], "v": s["gs"], "c": green_c,
                 "tip": [t(f"{L.num(s['gr'])} famiglie verdi su {L.num(s['fam'])}", f"{L.num(s['gr'])} green families of {L.num(s['fam'])}"), t(f"{L.mld(s['esl'])} di aiuti", f"{L.mld(s['esl'])} of aid")]} for s in inn["green_sectors"]]
        return B.figure("verdi-settori", t("I settori più verdi", "The greenest sectors"), ranked(rows, [L.num(s["gr"]) for s in inn["green_sectors"]], 1, of100, lw=300, head="%", head2=t("n.", "no.")),
                        t(f"Prime {len(rows)} divisioni ATECO per quota di famiglie verdi, tra quelle con almeno {SECTOR_MIN} famiglie. A destra il numero", f"Top {len(rows)} ATECO divisions by share of green families, among those with at least {SECTOR_MIN} families. On the right, the number"),
                        table=([t("Settore", "Sector"), "ATECO", green, t("famiglie in tutto", "families in all"), (share, 1), (t("aiuti, mld €", "aid, €bn"), 2)],
                               [[sector(s["lab"], en), s["code"], s["gr"], s["fam"], s["gr"] / s["fam"] * 100, float(s["esl"])] for s in inn["green_sectors"]]))

    # ── reach ───────────────────────────────────────────────────────────────
    def inn_reach():
        z = P["size_dist"]
        name = {"1": t("Una sola domanda", "A single application"), "2-3": t("2 o 3 domande", "2 or 3 applications"), "4-9": t("Da 4 a 9 domande", "4 to 9 applications"), "10+": t("10 o più domande", "10 or more applications")}
        return B.figure("portata", t("Famiglie per numero di domande", "Families by number of applications"), B.ranked([{"l": name[k], "v": z[k]} for k in name], 0, fam, share=P["n_fam"], head=fam, lw=248),
                        t("Famiglie brevettuali dei beneficiari", "Patent families of the beneficiaries"),
                        table=([t("Domande per famiglia", "Applications per family"), fam, (share, 1)], [[name[k], z[k], z[k] / P["n_fam"] * 100] for k in name]))

    def inn_reach_facts():
        return B.facts([
            (t("Domande per famiglia, in media", "Applications per family, on average"), L.num(P["avg_size"], 1), t(f"{L.num(P['n_appln'])} domande per {L.num(P['n_fam'])} famiglie", f"{L.num(P['n_appln'])} applications for {L.num(P['n_fam'])} families")),
            (t("Famiglie con più di una domanda", "Families with more than one application"), L.pct(P["multi_pct"], 1), t(f"{L.num(P['multi'])} famiglie", f"{L.num(P['multi'])} families"))])

    # ── public research ─────────────────────────────────────────────────────
    cofiled = t("famiglie con la ricerca pubblica", "families with public research")

    def inn_collab_split():
        parts = [(uni_c, t("con la ricerca pubblica", "with public research"), P["pubcollab"]), (s3, t("con altri richiedenti", "with other applicants"), P["coappl"] - P["pubcollab"]), (s5, t("un solo richiedente", "a single applicant"), P["n_fam"] - P["coappl"])]
        pc = lambda v: v / P["n_fam"] * 100
        return B.figure("co-depositi", t("Depositi singoli e co-depositi", "Single filings and co-filings"), split([(c, pc(v)) for c, _, v in parts], ", ".join(f"{lab} {L.pct(pc(v), 1)}" for _, lab, v in parts)),
                        t("Quota delle famiglie brevettuali dei beneficiari", "Share of the beneficiaries’ patent families"), key=[(c, lab, L.pct(pc(v), 1)) for c, lab, v in parts],
                        table=([t("Deposito", "Filing"), fam, (share, 1)], [[lab, v, pc(v)] for _, lab, v in parts]))

    def inn_collab_facts():
        return B.facts([
            (t("Famiglie co-depositate", "Co-filed families"), L.pct(P["coappl_pct"], 1), t(f"{L.num(P['coappl'])} con due o più richiedenti", f"{L.num(P['coappl'])} with two or more applicants")),
            (t("Co-depositi con la ricerca pubblica", "Co-filings with public research"), L.pct(P["pubcollab"] / P["coappl"] * 100, 1), t(f"{L.num(P['pubcollab'])} su {L.num(P['coappl'])}", f"{L.num(P['pubcollab'])} of {L.num(P['coappl'])}"))])

    def inn_collab_n():
        return ranking("ricerca-numero", t("Chi deposita di più con la ricerca pubblica", "Who files the most with public research"), t(f"Primi quindici per numero, con almeno {COLLAB_MIN} famiglie in tutto. A destra la quota", f"Top fifteen by number, with at least {COLLAB_MIN} families in all. On the right, the share"), inn["collab_top"], "pc", ink, cofiled)

    def inn_collab_share():
        return ranking("ricerca-quota", t("Per chi la collaborazione pesa di più", "Where collaboration weighs most"), t(f"Primi quindici per quota, con almeno {COLLAB_SHARE_MIN} famiglie e {COLLAB_SHARE_N} co-depositi. A destra il numero", f"Top fifteen by share, with at least {COLLAB_SHARE_MIN} families and {COLLAB_SHARE_N} co-filings. On the right, the number"), inn["collab_int"], "pc", ink, cofiled, True)

    # ── numbers for the text ────────────────────────────────────────────────
    listed_firms = {r["nm"]: r["fam"] for k in ("top_firms", "green_top", "green_int", "collab_top", "collab_int") for r in inn[k]}
    doubtful = sum(n for nm, n in listed_firms.items() if firm({"nm": nm}).endswith("*")) / M["fam_links"] * 100
    years = inn["by_year"]
    fossil = [period("dy", a, a + 9) for a in (1990, 2000, 2010, 2020)]
    naples = order.index("ITF33") + 1
    claim([r["nuts3"][:5] for r in by_aid[:3]] == ["ITC4C", "ITI43", "ITF33"] and order[:2] == ["ITC4C", "ITI43"], "Roma è seconda per aiuti e per brevetti, Napoli terza per aiuti")
    th = {1: "st", 2: "nd", 3: "rd"}.get(naples % 10 if naples % 100 not in (11, 12, 13) else 0, "th")
    text = dict(M=M, P=P, naples=t(f"{naples}ª", f"{naples}{th}"), il=il, prep=prep, holders=HOLDERS, uni=word(sum(is_uni(r) for r in top20), L.code), edition=EDITION[en], match_pct=M["tot_esl_mld"] / D.tot * 100, firm_pct=firm_pct, aid_pct=aid_pct, ratio=aid_pct / firm_pct,
                top=top, top_name=top_name, top_aid=t(f" ed è tra i primi {among} beneficiari del registro", f" and is among the register’s top {among} beneficiaries") if among else "", best=gap[:2], worst=gap[-1], next_worst=listed([low(s) for s in gap[-2:-7:-1]]), low=low,
                first=N[order[0]], second=N[order[1]], of_top=t(f", di cui {L.num(top['fam'])} di {top_name}", f", of which {L.num(top['fam'])} belong to {top_name}") if prov(top) == N[order[1]]["nm"] else "", town=town, then=listed([town(N[k]["nm"]) for k in order[2:7]]),
                rome=N["ITI43"], rome_is={1: t("prima", "first"), 2: t("seconda", "second"), 3: t("terza", "third")}.get(rome, t(f"{rome}ª", f"number {rome}")), bologna=N["ITH55"], mean=sum(v["fam"] for v in N.values()) / sum(v["nf"] for v in N.values()) * 1000, doubtful=doubtful, with_research=FIRMS_WITH_RESEARCH,
                y0=min(years), y1=max(years), start=D.years[0], before_pct=sum(v for y, v in years.items() if y < D.years[0]) / sum(years.values()) * 100,
                soe=S["meta"], soe_top=soe[0], soe_next=", ".join(nice(e["nm"]) + (f" ({tech(e).lower()})" if tech(e) else "") for e in soe[1:6]),
                green_90s=period("gr", 1990, 1999), green_20s=period("gr", 2020), fossil=fossil, bio_pct=D.bio / D.meta["esl_green_mld"] * 100)
    return dict(inn=text, **{f.__name__: f for f in (
        inn_ruler, inn_facts, inn_split, inn_top_facts, inn_top, inn_gap, inn_map, inn_years, inn_soe, inn_soe_years, inn_green_facts, inn_green_years, inn_green_n, inn_green_share,
        inn_green_sectors, inn_reach, inn_reach_facts, inn_collab_split, inn_collab_facts, inn_collab_n, inn_collab_share)})
