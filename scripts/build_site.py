#!/usr/bin/env python3
"""Generate every page of site/ (Italian) and site/en/ (English) from
data/generated/*.json and the templates in scripts/sitegen/templates/.

  python3 scripts/build_site.py                  # all pages, both languages
  python3 scripts/build_site.py panorama index   # only these pages

Needs only the Python standard library. Text lives in the templates, charts are
described in scripts/sitegen/pages/*.py, numbers come from the JSON files, so
after a data update it is enough to run this script again.
"""
import argparse
import importlib
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from sitegen import data                                          # noqa: E402
from sitegen.engine import Blocks, FALSE, Lang, claim, esc, render, word       # noqa: E402
from sitegen.glossary import fill, SLOT                           # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
TPL = ROOT / "scripts" / "sitegen" / "templates"
URL = "https://salvatorefinizio.github.io/aiuti-stato-rna/"
MODULES = ["home", "panorama", "geografia", "controllate", "quadro", "green", "innovazione", "esploratore", "dashboard"]
NAV = [("panorama", "Panorama", "Overview"), ("geografia", "Geografia", "Geography"), ("controllate", "Partecipate", "State holdings"),
       ("quadro-giuridico", "Quadro giuridico", "Legal framework"), ("green-digitale", "Green e digitale", "Green and digital"),
       ("innovazione", "Innovazione", "Innovation"), ("esploratore", "Esploratore", "Explorer")]
# page: (title it, title en, description it, description en, extra scripts)
PAGES = {
    "index": ("Aiuti di Stato in Italia, {years}", "State aid in Italy, {years}",
              "Dieci anni di aiuti di Stato alle imprese italiane, nei dati del Registro Nazionale Aiuti: quanto, a chi, con quali regole.",
              "Ten years of State aid to Italian firms, read from the national register: how much, to whom, under which rules.", []),
    "panorama": ("Aziende, settori e obiettivi", "Companies, sectors and objectives",
                 "Chi riceve gli aiuti di Stato in Italia, in quali settori e per quali obiettivi.", "Who receives State aid in Italy, in which sectors and for what purpose.", []),
    "geografia": ("Geografia degli aiuti", "Geography of aid", "Gli aiuti di Stato per regione e provincia: totale, per abitante e concentrazione.",
                  "State aid by region and province: total, per resident and concentration.", ["geo-regions", "geo-provinces"]),
    "controllate": ("Le partecipate pubbliche", "State holdings", "Le società partecipate dai ministeri, da CDP e dai loro grandi gruppi che ricevono aiuti di Stato: quanto, con quali strumenti, dove.",
                    "Companies held by Italian ministries, by the State lender CDP and by their large groups that receive State aid: how much, through which instruments, where.", []),
    "quadro-giuridico": ("Con quali regole si concedono gli aiuti", "The rules behind State aid", "Basi giuridiche europee e strumenti degli aiuti di Stato italiani.",
                         "EU legal bases and instruments of Italian State aid.", []),
    "green-digitale": ("Green e digitale", "Green and digital", "Gli aiuti di Stato nei settori dell’energia e del digitale: chi li riceve, chi li concede, con quali misure.",
                       "State aid in the energy and digital sectors: who receives it, who grants it and under which schemes.", []),
    "innovazione": ("L’aiuto di Stato raggiunge chi innova?", "Does State aid reach innovators?", "I beneficiari degli aiuti incrociati con i loro brevetti.",
                    "Aid beneficiaries matched with their patents.", ["geo-provinces"]),
    "esploratore": ("Esploratore delle partecipate pubbliche", "Explorer of State holdings", "Il grafo delle società partecipate dai ministeri, da CDP e dai loro grandi gruppi: chi ha quote di chi.",
                    "The graph of companies held by Italian ministries, by CDP and by their large groups: who holds a stake in whom.", []),
    "dashboard": ("In una sola pagina", "On a single page", "Le sezioni principali del sito in sequenza, con metodo e fonti.",
                  "The main sections of the site in sequence, with method and sources.", ["geo-regions"]),
}


def build(page, D, code):
    L, B = Lang(code), None
    B = Blocks(L)
    t, en = L.t, L.en
    ti, te, di, de, extra = PAGES[page]
    ti, te = (x.replace("{years}", f"{D.years[0]}–{D.years[-1]}") for x in (ti, te))
    root = "../" if en else ""
    ns = dict(D=D, code=code, t=t, en=en, tot=D.tot, num=L.num, short=L.short, mld=L.mld, bn=L.bn, mln=L.mln, pct=L.pct, il_pct=L.il_pct, esc=esc,
              key=B.key, ruler=B.ruler, rulers=B.rulers, facts=B.facts, claim=claim, word=lambda n, cap=False: word(n, code, cap), root=root, page=page,
              last_day=f"{D.last[en]} {D.LAST}", glossary=SLOT)
    for m in MODULES:
        try:
            mod = importlib.import_module(f"sitegen.pages.{m}")
        except ModuleNotFoundError as e:
            if e.name != f"sitegen.pages.{m}":
                raise
            continue
        ns.update(mod.figures(D, L, B))
    ns["section"] = lambda f: render((TPL / f"{f}.html").read_text(encoding="utf-8"), ns, L)
    ns["toc"] = lambda items: (f'<nav class="toc" aria-label="{t("In questa pagina", "On this page")}"><div class="wrap">'
                               + "".join(f'<a href="#{a}">{b}</a>' for a, b in items) + "</div></nav>")
    nav = "".join(f'<a href="{s}.html"{" aria-current=page" if s == page else ""}>{e if en else i}</a>' for s, i, e in NAV)
    slug = "" if page == "index" else f"{page}.html"
    scripts = [f"assets/{s}.js" for s in extra] + (["assets/explorer.js"] if page == "esploratore" else ["assets/charts.js"]) + ["assets/site.js"]
    ns.update(nav=nav, title=(te if en else ti) + ("" if page == "index" else t(" | Aiuti di Stato", " | Italian State aid")), description=de if en else di,
              url_it=URL + slug, url_en=URL + "en/" + slug, other=("../" if en else "en/") + (f"{page}.html"), body_class=f"p-{page} chap c-{'panorama' if page == 'index' else page}",
              scripts="".join(f'<script src="{root}{s}"></script>' for s in scripts))
    ns["foot"] = "" if page == "esploratore" else ns["section"]("foot")
    ns["body"] = ns["section"](page)
    return ROOT / "site" / ("en" if en else "") / f"{page}.html", fill(ns["section"]("base"), L)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pages", nargs="*", help="page names without .html; default: all")
    a = ap.parse_args()
    D = data.load(ROOT / "data" / "generated")
    files, typed = data.check(D)
    if files:
        sys.exit("The data files disagree with each other, nothing written. Run again the script that writes the file left behind (scripts/README.md, Run order):\n  " + "\n  ".join(files))
    if typed:
        sys.exit("The data files agree, but some figures are typed by hand and the data have moved on. Nothing written:\n  " + "\n  ".join(typed))
    done = [build(p, D, c) for p in a.pages or PAGES for c in ("it", "en")]                # all in memory first: the site changes all at once or not at all
    if FALSE:
        sys.exit("These sentences are no longer true with the current data, nothing written. Search scripts/sitegen for the words below, rewrite the sentence in Italian\n"
                 "and in English, then correct the condition in the claim(...) that quotes it, or the build will stop here again:\n  " + "\n  ".join(FALSE))
    for out, html in done:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
        print(f"  {out.relative_to(ROOT / 'site')}: {len(html) // 1024} KB")
