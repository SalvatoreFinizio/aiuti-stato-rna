"""Homepage: the monthly skyline and the menu of the eight sections."""
from math import fsum                 # the same last decimal with every version of Python

from ..data import at, month
from ..engine import claim


def biomethane_note(D, L):
    """The two lines under the label of the biomethane peak, here and on the green page."""
    n = L.num(D.bio_in_year, 1)
    return [L.t(f"{n} miliardi in tutto l’anno: gli importi", f"€{n} billion over the whole year: the amounts"), L.t("indicano 15 anni di tariffe registrati insieme", "indicate 15 years of tariffs booked at once")]


def figures(D, L, B):
    t = L.t

    def skyline():
        crisis = [D.monthly[m]["Risposta alle crisi"] for m in D.months]
        energy = [D.monthly[m]["Ambiente ed energia"] for m in D.months]
        rest = [fsum(D.monthly[m].values()) - c - e for m, c, e in zip(D.months, crisis, energy)]
        tot = {m: fsum(D.monthly[m].values()) for m in D.months}
        peak = max(tot, key=tot.get)
        bio = max((m for m in D.months if m[:4] == D.bio_year), key=tot.get)
        claim(peak == "2020-12", "Il mese più alto è dicembre 2020, per il Fondo di garanzia PMI")
        r3 = lambda xs: [round(x, 3) for x in xs]
        spec = {
            "from": D.months[0], "hero": True,
            "series": [{"k": "c", "label": t("risposta alle crisi", "crisis response"), "c": "var(--red)"},
                       {"k": "o", "label": t("altri obiettivi", "other objectives"), "c": "var(--blue)"},
                       {"k": "e", "label": t("ambiente ed energia", "environment and energy"), "c": "var(--green)"}],
            "v": {"c": r3(crisis), "e": r3(energy), "o": r3(rest)},
            "notes": [
                {"m": peak, "side": "right", "dx": 18, "dy": 14, "t": t(f"{L.num(tot[peak], 1)} miliardi {at(peak)}", f"€{L.num(tot[peak], 1)} billion {at(peak, True)}"),
                 "s": t(f"dic 2020: {L.num(tot[peak])} mld", f"Dec 2020: €{L.num(tot[peak])}bn"),
                 "l": [t("Fondo di garanzia PMI: lo Stato garantisce", "SME Guarantee Fund: the State backs"), t("i prestiti bancari durante il COVID", "bank loans during COVID")]},
                {"m": bio, "side": "left", "dx": 16, "dy": -64, "t": t(f"Biometano PNRR, {D.bio_year}", f"Recovery Plan biomethane, {D.bio_year}"), "s": t("biometano PNRR", "biomethane"),
                 "l": biomethane_note(D, L)}],
        }
        label = t(f"Aiuti per mese, da {month(D.months[0])} a {month(D.months[-1])}, in miliardi di euro, divisi tra risposta alle crisi, ambiente ed energia e altri obiettivi",
                  f"Aid by month, {month(D.months[0], True)} to {month(D.months[-1], True)}, in billions of euro, split into crisis response, environment and energy, and other objectives")
        return B.chart("months", spec, label=label, cls="hero-chart")

    def months_data():
        """The numbers of the skyline as a table and a CSV, like every other figure."""
        rows = [[m, *(float(D.monthly[m][k]) for k in ("Risposta alle crisi", "Ambiente ed energia")),
                 fsum(v for k, v in D.monthly[m].items() if k not in ("Risposta alle crisi", "Ambiente ed energia")), fsum(D.monthly[m].values())] for m in D.all_months]
        bn = t("mld €", "€bn")
        head = [t("Mese", "Month"), (t(f"risposta alle crisi, {bn}", f"crisis response, {bn}"), 3), (t(f"ambiente ed energia, {bn}", f"environment and energy, {bn}"), 3),
                (t(f"altri obiettivi, {bn}", f"other objectives, {bn}"), 3), (t(f"totale, {bn}", f"total, {bn}"), 3)]
        return (f'<details class="data"><summary>{t("Dati mensili", "Monthly data")}</summary><div class="scroll">{B.table(t("aiuti-mensili", "monthly-aid"), head, rows)}</div></details>'
                f'<button class="csv" type="button">{t("Scarica CSV", "Download CSV")}</button>')

    def caveat_2026(chart=False):
        when, y = D.bio_year, D.yearly[D.bio_year]["esl"]
        stops = ("", "") if when != D.PARTIAL else (f" L’anno si ferma {D.last[0]}" + (f", il grafico a {month(D.months[-1]).split()[0]}." if chart else "."),
                                                    f" The year stops at {D.last[1]}" + (f", the chart at the end of {month(D.months[-1], True).split()[0]}." if chart else "."))
        if chart and when != D.PARTIAL and D.cut[0]:                        # the year is over, but the last month is cut short
            stops = (f" {D.cut[0]}", f" {D.cut[1]}")
        return '<p class="note">' + t(
            f"<strong>Attenzione al {when}.</strong> {L.bn(D.bio_in_year)} dei {L.num(y, 1)} dell’anno vengono da una sola misura, il biometano del PNRR. Gli importi indicano che il registro contabilizza subito tutti i 15 anni di tariffa incentivante; senza il biometano, il {when} varrebbe circa {L.bn(y - D.bio_in_year, 0)}." + stops[0],
            f"<strong>A note on {when}.</strong> {L.bn(D.bio_in_year)} of the year’s {L.bn(y)} comes from a single scheme, Recovery Plan biomethane. The amounts indicate that the register books all 15 years of the incentive tariff up front; without biomethane, {when} would be worth about {L.bn(y - D.bio_in_year, 0)}." + stops[1]) + "</p>"

    def dates_note():
        dec = sum(D.monthly["2020-12"].values())
        return '<p class="note">' + t(
            f"<strong>Le date sono quelle del registro.</strong> Dei {L.bn(dec)} di dicembre 2020, {L.num(D.same_days, 1)} sono garanzie del Fondo PMI datate tutte 10, 20 o 31 dicembre: con ogni probabilità sono state registrate a blocchi, non concesse in quei giorni. Prima di agosto 2017, quando il registro è diventato operativo, le concessioni sono poche.",
            f"<strong>Dates are those of the register.</strong> Of the {L.bn(dec)} in December 2020, {L.bn(D.same_days)} is SME Fund guarantees, all dated 10, 20 or 31 December: in all likelihood they were recorded in batches, not granted on those days. Before August 2017, when the register came into operation, there are few awards.") + "</p>"

    def menu():
        """Eight large buttons, one per page, each in the colour of its page."""
        n, k = len(D.graph["nodes"]), len(D.graph["links"])
        items = [
            ("panorama", t("Panorama", "Overview"), t("Chi riceve gli aiuti, in quali settori e per quali obiettivi", "Who receives aid, in which sectors and for what purpose"), L.mld(D.crisis), t("per rispondere alle crisi", "for crisis response")),
            ("geografia", t("Geografia", "Geography"), t("Per regione, in totale e per abitante, e per provincia", "By region, in total and per resident, and by province"), L.mld(D.region["all"]["LOM"]), t("in Lombardia", "in Lombardy")),
            ("controllate", t("Partecipate", "State holdings"), t("Le società partecipate dai ministeri, da Cassa Depositi e Prestiti e dai loro grandi gruppi", "Companies held by ministries, by Cassa Depositi e Prestiti and by their large groups"), L.mld(D.soe["esl_mld"]), t(f"a {D.soe['n_soe']} società", f"to {D.soe['n_soe']} companies")),
            ("quadro-giuridico", t("Quadro giuridico", "Legal framework"), t("Le regole europee e gli strumenti con cui si concede un aiuto", "The EU rules and the instruments behind each award"), L.mld(D.instr["GUARANTEE"]), t("in garanzie", "in guarantees")),
            ("green-digitale", t("Green e digitale", "Green and digital"), t("Quanto va alle imprese dell’energia e del digitale", "How much goes to energy and digital firms"), L.mld(D.meta["esl_green_mld"]), t("nel perimetro green", "in the green scope")),
            ("innovazione", t("Innovazione", "Innovation"), t("Se gli aiuti arrivano alle imprese che brevettano", "Whether aid reaches the firms that patent"), L.mld(D.inn["meta"]["pat_esl_mld"]), t("a chi ha almeno un brevetto", "to firms with at least one patent")),
            ("esploratore", t("Esploratore", "Explorer"), t("Chi possiede chi: il grafo delle partecipate pubbliche, da navigare", "Who owns whom: a graph of State holdings to browse"), f"{n} " + t("entità", "entities"), f"{k} " + t("legami", "links")),
            ("dashboard", t("In una sola pagina", "On a single page"), t("Le sezioni principali una dopo l’altra, con il metodo e le fonti", "The main sections in sequence, with method and sources"), None, None),
        ]
        go = '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
        stripes = "".join(f'<i class="c-{slug}"></i>' for slug, *_ in items[:-1])
        out = []
        for slug, name, desc, value, lab in items:
            foot = f"<b>{value}</b>{lab}" if value else f'<span class="all" aria-hidden="true">{stripes}</span>'
            out.append(f'<a class="tile chap c-{slug}" href="{slug}.html"><span class="t">{name}</span><span class="d">{desc}</span><span class="m">{foot}</span>{go}</a>')
        return f'<nav class="tiles" aria-labelledby="temi">{"".join(out)}</nav>'

    return dict(skyline=skyline, caveat_2026=caveat_2026, dates_note=dates_note, months_data=months_data, menu=menu)
