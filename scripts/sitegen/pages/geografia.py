"""Geography: regions (three measures, year by year) and provinces."""

from ..data import province
from ..engine import claim

# From data/firms_all.csv less the firms of data/firms_bvdid.csv, December 2026. These figures are
# in no datamart: update them together with by_nuts3.json.
UNMATCHED = dict(people_bn=24.9, people_m=1.96, firms_bn=20.6, firms_k=405,
                 retail=5.7, food=4.3, energy=3.7, building=2.3)


FEW = 100            # firms: below this a province has no data worth a colour. Orbis gives four to Barletta-Andria-Trani


def figures(D, L, B):
    t, en = L.t, L.en
    names = {k: (D.REG_EN.get(k, v) if en else v) for k, v in D.REG.items()}
    mapped = sum(r["esl_mld"] for r in D.nuts3 if not r["nuts3"].startswith("N/D"))

    def merged(d):                               # Bolzano and Trento are one region on the map
        d = dict(d)
        if "BZ" in d or "TN" in d:
            d["TAA"] = d.pop("BZ", 0) + d.pop("TN", 0) + d.get("TAA", 0)
        return d

    def regions_ruler():
        a = sorted(merged(D.region["all"]).items(), key=lambda kv: -kv[1])[:3]
        return B.ruler(D.tot, [(f"var(--s{i + 1})", names[k], v) for i, (k, v) in enumerate(a)], t("altre regioni e aiuti su più regioni", "other regions and multi-region aid"))

    def map_regions():
        esl = {"all": merged(D.region["all"]), **{y: merged(v) for y, v in D.region["by_year"].items()}}
        cap = {y: {k: v / D.POP[k] * 1000 for k, v in d.items() if k in D.POP} for y, d in esl.items()}
        conc = {"all": D.region_conc["all"], **D.region_conc["by_year"]}
        hhi = {y: {k: v["hhi"] for k, v in d.items()} for y, d in conc.items()}
        top1 = {y: {k: t(f"Prima impresa: {L.pct(v['top1'])} degli aiuti", f"Top firm: {L.pct(v['top1'])} of aid") for k, v in d.items()} for y, d in conc.items()}
        total = {"all": D.tot, **{y: D.yearly[y]["esl"] for y in D.years}}
        pct1 = lambda x: "<" + L.pct(.1, 1) if x < .05 else L.pct(x, 1)
        share = {y: {k: t(f"{pct1(v / total[y] * 100)} degli aiuti" + ("" if y == "all" else f" del {y}"), f"{pct1(v / total[y] * 100)} of " + ("all aid" if y == "all" else f"aid in {y}")) for k, v in d.items()} for y, d in esl.items()}
        r = lambda dd, n: {y: {k: round(v, n) for k, v in d.items()} for y, d in dd.items()}
        sums = {}
        for y in ["all"] + D.years:
            Y = {"esl": D.tot, "green": D.meta["esl_green_mld"], "digital": D.meta["esl_digital_mld"], "n": D.n} if y == "all" else D.yearly[y]
            when = t("Tutto il periodo", "Whole period") if y == "all" else f"{y}, {t('dati parziali', 'partial data')}" if y in ("2016", "2017", D.PARTIAL) else y
            d = lambda x: 2 if x < 1 else 1                                  # 2016 and 2017 are small: two decimals, and awards in full
            n = L.mln(Y["n"] / 1e6) + t(" di", "") if Y["n"] >= 1e6 else L.num(Y["n"])
            sums[y] = t(f"{when}: <b>{L.bn(Y['esl'], d(Y['esl']))}</b> in tutta Italia, di cui {L.mld(Y['green'], d(Y['green']))} nel perimetro green e {L.mld(Y['digital'], d(Y['digital']))} in quello digitale; {n} concessioni",
                        f"{when}: <b>{L.bn(Y['esl'], d(Y['esl']))}</b> across Italy, of which {L.mld(Y['green'], d(Y['green']))} in the green scope and {L.mld(Y['digital'], d(Y['digital']))} in the digital one; {n} awards")
        classes = t("Cinque classi, di norma con lo stesso numero di regioni, ricalcolate per ogni indicatore e anno", "Five classes, normally with equal numbers of regions, recomputed for each indicator and year")
        spec = {"geo": "regions", "names": names, "years": D.years, "all": t("Tutto", "All"), "top": 10, "sums": sums,
                "v": {"esl": r(esl, 4), "cap": r(cap, 3), "hhi": r(hhi, 1)}, "tip": {"esl": share, "hhi": top1}, "nodata": t("nessun dato", "no data"),
                "metrics": [{"k": "esl", "label": t("Totale", "Total"), "dec": 1, "yearDec": 2, "unit": t("mld", "bn"), "legend": t("Aiuti in miliardi di euro. ", "Aid in billions of euro. ") + classes, "list": t("Prime dieci regioni, miliardi di euro", "Top ten regions, billions of euro")},
                            {"k": "cap", "label": t("Per abitante", "Per resident"), "dec": 0, "pre": "€" if en else "", "suf": "" if en else " €", "legend": t("Aiuti per abitante in euro. ", "Aid per resident in euro. ") + classes, "list": t("Prime dieci regioni, euro per abitante", "Top ten regions, euro per resident")},
                            {"k": "hhi", "label": t("Concentrazione", "Concentration"), "dec": 0, "legend": t("Indice di Herfindahl. ", "Herfindahl index. ") + classes, "list": t("Prime dieci regioni, indice di Herfindahl", "Top ten regions, Herfindahl index")}]}
        period = {"all": f"{D.years[0]}–{D.years[-1]}", **{y: y for y in D.years}}
        rows = [[period[y], names[k], float(v), v / total[y] * 100, float(cap[y][k]), *([float(conc[y][k]["hhi"]), float(conc[y][k]["top1"])] if k in conc.get(y, {}) else [None, None])]
                for y in ["all"] + D.years for k, v in sorted(esl[y].items(), key=lambda kv: -kv[1])]
        return B.figure("mappa-regioni", t("Aiuti per regione", "Aid by region"), B.chart("map", spec, cls="map-box", h=680),
                        t("Regione indicata nel registro. Scegli l’indicatore e l’anno. A righe, le regioni senza concessioni", "Region recorded in the register. Choose an indicator and a year. Regions with no awards are hatched"), wide=True,
                        note=t("La concentrazione è l’indice di Herfindahl, da 0 a 10.000: più è alto, più gli aiuti della regione vanno a poche imprese. Due importi anomali gonfiano totali, valori per abitante e concentrazione: BAR.MA snc in Veneto, 2,41 mld nel 2025, e Vercelli srl in Piemonte, 3,05 mld nel 2021. Popolazione ISTAT al 1° gennaio 2025. Le concessioni attribuite a più regioni sono escluse, per non contarle due volte.",
                               "Concentration is the Herfindahl index, from 0 to 10,000: the higher it is, the more a region’s aid goes to a few firms. Two anomalous amounts inflate totals, per-resident figures and concentration: BAR.MA snc in Veneto, €2.41bn in 2025, and Vercelli srl in Piedmont, €3.05bn in 2021. ISTAT population on 1 January 2025. Awards assigned to several regions are left out, to avoid counting them twice."),
                        table=([t("Periodo", "Period"), t("Regione", "Region"), (t("mld €", "€bn"), 3), (t("quota %", "share %"), 1), (t("€ per abitante", "€ per resident"), 0), ("HHI", 1), (t("prima impresa, %", "top firm, %"), 1)], rows))

    def map_provinces():
        P = {r["nuts3"].split(" - ")[0]: (province(r["nuts3"].split(" - ", 1)[1], en), r["esl_mld"], r["n_firms"], r["esl_mld"] / mapped * 100) for r in D.nuts3 if not r["nuts3"].startswith("N/D") and r["n_firms"] >= FEW}
        esl = {k: round(v[1], 4) for k, v in P.items()}
        per = {k: round(v[1] * 1e6 / v[2], 1) for k, v in P.items() if v[2]}
        tip = {k: t(f"{L.num(v[2])} imprese, {L.pct(v[3], 1)} degli aiuti sulla mappa", f"{L.num(v[2])} firms, {L.pct(v[3], 1)} of the aid on the map") for k, v in P.items()}
        classes = t("Cinque classi con lo stesso numero di province", "Five classes with equal numbers of provinces")
        spec = {"geo": "provinces", "names": {**{k: v[0] for k, v in P.items()}, "ITG2H": "Sud Sardegna", "ITF48": "Barletta-Andria-Trani"}, "top": 15, "v": {"esl": {"all": esl}, "per": {"all": per}}, "tip": {"esl": {"all": tip}, "per": {"all": tip}}, "nodata": t("dato non disponibile", "no data available"),
                "metrics": [{"k": "esl", "label": t("Totale", "Total"), "dec": 1, "unit": t("mld", "bn"), "legend": t("Aiuti in miliardi di euro. ", "Aid in billions of euro. ") + classes, "list": t("Prime quindici province, miliardi di euro", "Top fifteen provinces, billions of euro")},
                            {"k": "per", "label": t("Media per impresa", "Average per firm"), "dec": 0, "pre": "€" if en else "", "suf": "k" if en else " mila €", "legend": t("Aiuto medio per impresa in migliaia di euro. ", "Average aid per firm in thousands of euro. ") + classes, "list": t("Prime quindici province, aiuto medio", "Top fifteen provinces, average aid")}]}
        rows = [[v[0], float(v[1]), int(v[2]), float(per.get(k, 0))] for k, v in sorted(P.items(), key=lambda kv: -kv[1][1])]
        return B.figure("mappa-province", t("Aiuti per provincia", "Aid by province"), B.chart("map", spec, cls="map-box", h=680),
                        t("Provincia indicata da Orbis. Le aree a righe non hanno dati", "Province given by Orbis. Hatched areas have no data"), wide=True,
                        note=t("Cuneo risente di Vercelli srl e Venezia di BAR.MA snc, due importi anomali. Orbis non colloca quasi nessuna impresa nel Sud Sardegna e a Barletta-Andria-Trani: con ogni probabilità risultano nelle province vicine.",
                               "Cuneo reflects Vercelli srl and Venice BAR.MA snc, two anomalous amounts. Orbis places almost no firms in Sud Sardegna and Barletta-Andria-Trani: in all likelihood they appear under the neighbouring provinces."),
                        table=([t("Provincia", "Province"), (t("mld €", "€bn"), 3), t("imprese", "firms"), (t("migliaia di € per impresa", "€ thousand per firm"), 1)], rows))

    top = sorted((r for r in D.nuts3 if not r["nuts3"].startswith("N/D")), key=lambda r: -r["esl_mld"])
    town = lambda r: province(r["nuts3"].split(" - ", 1)[1], en)
    claim(D.region_conc["all"]["LAZ"]["top1"] == max(v["top1"] for v in D.region_conc["all"].values()) and D.top[0].name == "Enel", "Nel Lazio la prima impresa, Enel, raccoglie la quota più alta")
    claim(town(top[1]).startswith(("Roma", "Rome")) and top[1]["esl_mld"] > D.region["all"]["LAZ"], "Roma supera l’intero Lazio della mappa delle regioni")
    geo = dict(town=town, lazio=D.region_conc["all"]["LAZ"]["top1"], mapped=mapped, matched=D.nuts_meta["esl_matched_mld"], firms=D.nuts_meta["firms_matched"], first=top[0], second=top[1], third=top[2],
               missing=D.nuts_meta["esl_total_mld"] - D.nuts_meta["esl_matched_mld"], placeless=D.nuts_meta["esl_matched_mld"] - mapped, U=UNMATCHED)
    return dict(regions_ruler=regions_ruler, map_regions=map_regions, map_provinces=map_provinces, geo=geo)
