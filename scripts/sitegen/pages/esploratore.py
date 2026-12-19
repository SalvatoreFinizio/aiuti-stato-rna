"""Explorer: the graph of public companies. Names and data are prepared here,
the drawing is web/src/explorer.ts."""
import collections
import json
import re

from ..data import region
from ..engine import esc
from ..names import LEGAL, nice, WITH

# Where names.nice cannot know better, by node id: the name to show and, if it says more, the one in the MEF table.
NAMES = {
    "ENI SUSTAINABLE MOBILITY": ("Enilive", "Ex Eni Sustainable Mobility"), "MERCITALIA LOGISTICS": ("FS Logistix", "Ex Mercitalia Logistics"),
    "RAFFINERIA DI GELA": ("Bioraffineria di Gela", "Ex Raffineria di Gela"), "TIVU": ("Tivù",), "AREXPO": ("Principia", "Ex Arexpo"),
    "INDUSTRIA ITALIANA AUTOBUS": ("Menarini", "Ex Industria Italiana Autobus"),
    "ACCIAIERIE D ITALIA HOLDING": ("Acciaierie d’Italia", "Acciaierie d’Italia Holding"),
    "AGENZIA ATTR INVEST INVITALIA": ("Invitalia", "Agenzia per l’attrazione degli investimenti"),
    "AGI AGENZIA GIORNALISTICA ITALIA": ("AGI Agenzia Giornalistica Italia",),
    "AIACE REOCO": ("Aiace ReoCo",),
    "ALES ARTE LAVORO E SERVIZI": ("Ales", "Arte Lavoro e Servizi"),
    "ANSALDOBREDA": ("AnsaldoBreda",),
    "AU ACQUIRENTE UNICO": ("Acquirente Unico",),
    "BANCA MONTE DEI PASCHI DI SIENA": ("Monte dei Paschi di Siena", "Banca Monte dei Paschi di Siena"),
    "BANCOPOSTA FONDI SGR": ("BancoPosta Fondi SGR",),
    "CDP": ("CDP", "Cassa Depositi e Prestiti"),
    "CESI CENTRO ELETTROTECNICO SPERIMENTALE ITALIANO GIACINTO MOTTA": ("CESI", "Centro Elettrotecnico Sperimentale Italiano Giacinto Motta"),
    "CFI COOPERAZIONE FINANZA IMPRESA": ("CFI Cooperazione Finanza Impresa",),
    "CONSORZIO PER I SERVIZI DI TELEFONIA MOBILE": ("Consorzio per i Servizi di Telefonia Mobile",),
    "CONSORZIO PER L ATTUAZIONE DEL PROGETTO DIVERTOR TOKAMAK TEST DTT": ("Consorzio Divertor Tokamak Test", "Consorzio per l’attuazione del progetto Divertor Tokamak Test (DTT)"),
    "DRI D ITALIA": ("DRI d’Italia",),
    "ENEA REOCO": ("Enea ReoCo",),
    "ENIMED ENI MEDITERRANEA IDROCARBURI": ("EniMed", "Eni Mediterranea Idrocarburi"),
    "FER CREDIT SERVIZI FINANZIARI": ("Fercredit", "Fer Credit Servizi Finanziari"),
    "FERROVIE DEL SUD EST E SERVIZI AUTOMOBILISTICI": ("Ferrovie del Sud Est", "Ferrovie del Sud Est e Servizi Automobilistici"),
    "FONDO ITALIANO DI INVESTIMENTO SGR": ("Fondo Italiano d’Investimento SGR",),
    "GME GESTORE DEI MERCATI ENERGETICI": ("GME Gestore dei Mercati Energetici",),
    "IAMCO INTERNATIONAL AEROSPACE MANAGEMENT COMPANY": ("IAMCO", "International Aerospace Management Company"),
    "INFRASTRUTTURE MILANO CORTINA 2020 2026": ("Infrastrutture Milano Cortina", "Società Infrastrutture Milano Cortina 2020-2026"),
    "INTERPORTO TOSCANO A VESPUCCI LIVORNO GUASTICCE": ("Interporto Toscano Vespucci", "Interporto Toscano A. Vespucci Livorno Guasticce"),
    "IP INIZIATIVE PORTUALI PORTO ROMANO": ("Iniziative Portuali Porto Romano",),
    "ITALIA TRASPORTO AEREO": ("ITA Airways", "Italia Trasporto Aereo"),
    "MEDIOCREDITO CENTRALE BANCA MEZZOGIORNO": ("Mediocredito Centrale", "Mediocredito Centrale, Banca Mezzogiorno"),
    "MICROCREDITO DI SOLIDARIETA": ("Microcredito di Solidarietà",),
    "NUCLECO SOCIET PER L ECOINGEGNERIA NUCLEARE": ("Nucleco", "Società per l’Ecoingegneria Nucleare"),
    "OPEN FIBER HOLDINGS": ("Open Fiber", "Open Fiber Holdings"),
    "ORIZZONTE SISTEMI NAVALI": ("Orizzonte Sistemi Navali",),
    "REPLICA SOCIETA DI INTERMEDIAZIONE IMMOBILIARE": ("Replica", "Società di Intermediazione Mobiliare"),
    "RFI RETE FERROVIARIA ITALIANA": ("RFI Rete Ferroviaria Italiana",),
    "RSE RICERCA SUL SISTEMA ENERGETICO": ("RSE Ricerca sul Sistema Energetico",),
    "SALP SOCIET APPALTO LAVORI PUBBLICI": ("SALP", "Società Appalto Lavori Pubblici"),
    "SFBM SERVIZI FONDO BOMBOLE METANO": ("SFBM Servizi Fondo Bombole Metano",),
    "SOCIET OLEODOTTI MERIDIONALI SOM": ("Società Oleodotti Meridionali",),
    "SOGIN": ("Sogin",),
    "STM HOLDING": ("STMicroelectronics", "STM Holding"),
    "TATOOINE LEASECO": ("Tatooine LeaseCo",),
    "TECHNO SKY TECHNOLOGIES FOR AIR TRAFFIC MANAGEMENT": ("Techno Sky", "Techno Sky Technologies for Air Traffic Management"),
    "TERNA RETE ELETTRICA NAZIONALE": ("Terna", "Rete Elettrica Nazionale"),
    "TRENO ALTA VELOCITA V": ("Treno Alta Velocità", "Treno Alta Velocità, TAV"),
}
UPPER = set("AXA ANPAL CDPE CTC FCT IEOC REDO SGR SITA SPV UTM".split())       # acronyms missing from names.KEEP
# shorter names for the graph and the list, then the acronyms used on a phone
SHORT = {"STATO": ("Stato", "State"), "FERROVIE DELLO STATO ITALIANE": ("Ferrovie dello Stato",) * 2, "BANCA MONTE DEI PASCHI DI SIENA": ("Monte dei Paschi",) * 2}
ACRONYM = {"FERROVIE DELLO STATO ITALIANE": "FS", "BANCA MONTE DEI PASCHI DI SIENA": "MPS", "STM HOLDING": "STM"}
# colours of the large groups. Neighbours around the graph stay apart for colour-blind readers
HUE = {"LEONARDO": "sky", "AGENZIA ATTR INVEST INVITALIA": "yellow", "CDP": "blue", "POSTE ITALIANE": "orange", "ENI": "teal", "BANCA MONTE DEI PASCHI DI SIENA": "violet", "ENEL": "green",
       "FERROVIE DELLO STATO ITALIANE": "plum"}
KIND = {"stato": 0, "ministero": 1, "societa": 2}
OFFICES = {                        # State and ministries: name on the graph, full name
    "STATO": (("Stato italiano", "Italian State"), ("Al vertice di tutte le catene di partecipazione", "At the top of every chain of ownership")),
    "MEF": (("MEF", "MEF"), ("Ministero dell’Economia e delle Finanze", "Ministry of Economy and Finance")),
    "MIN_AGRI": (("Agricoltura", "Agriculture"), ("Ministero dell’Agricoltura", "Ministry of Agriculture")),
    "MIN_CULTURA": (("Cultura", "Culture"), ("Ministero della Cultura", "Ministry of Culture")),
    "MIN_DIFESA": (("Difesa", "Defence"), ("Ministero della Difesa", "Ministry of Defence")),
    "MIN_MIMIT": (("Imprese", "Enterprises"), ("Ministero delle Imprese e del Made in Italy", "Ministry of Enterprises and Made in Italy")),
    "MIN_MIT": (("Infrastrutture", "Infrastructure"), ("Ministero delle Infrastrutture e dei Trasporti", "Ministry of Infrastructure and Transport")),
}
# Notes of the MEF table, rewritten. A stake held by a second shareholder is a link of its own, so it is not repeated.
NOTES = [
    ("(C) Società con azioni quotate in borsa", ("Quotata in borsa", "Listed on the stock exchange")),
    ("(A) CDP detiene una partecipazione del 25,76%", ("L’elenco del MEF dà due cifre per la quota di CDP: 26,21% e, in nota, 25,76%", "The MEF table gives two figures for the CDP stake: 26.21% and, in a note, 25.76%")),
    ("(B) Detiene il 28,23% di STMicroelectronics", ("La quota è nella STM Holding, che possiede il 28,23% di STMicroelectronics", "The stake is in STM Holding, which owns 28.23% of STMicroelectronics")),
    ("Orbis, giugno 2026", ("Manca dall’elenco del MEF: quota da Orbis, giugno 2026", "Missing from the MEF table: stake from Orbis, June 2026")),
    ("Joint venture: 50% + 1 azione Eni", ("Manca dall’elenco del MEF: joint venture con FIB (Seri Industrial), Eni ha il 50% più un’azione, secondo un suo comunicato di settembre 2025", "Missing from the MEF table: joint venture with FIB (Seri Industrial), Eni holds 50% plus one share, according to its press release of September 2025")),
    ("Quota non verificata", ("Manca dall’elenco del MEF, quota non verificata. Da ottobre 2026 Plenitude è a controllo congiunto di Eni (65,03%) e Ares, secondo Eni", "Missing from the MEF table, stake not verified. Since October 2026 Plenitude has been jointly controlled by Eni (65.03%) and Ares, according to Eni")),
    ("Quota delle azioni ordinarie dopo l'offerta di Poste", ("Manca dall’elenco del MEF: quota delle azioni ordinarie dopo l’offerta di Poste, al 30 settembre 2026, secondo TIM", "Missing from the MEF table: share of ordinary shares after Poste’s offer, at 30 September 2026, according to TIM")),
    ("Società cessata al 31/12/2022", ("Società cessata a fine 2022, quota ceduta a CDP Equity", "Dissolved at the end of 2022, stake transferred to CDP Equity")),
]


def clean(n):
    """Readable name of a company of the graph."""
    if n["id"] in NAMES:
        return NAMES[n["id"]][0]
    raw = re.sub(r"[\s,]*\bs\.?\s?(c\.?\s?p\.?\s?a|s\.?\s?d\.?\s?a\.?\s?r\.?\s?l)\b\.?\s*$", "", n["label"], flags=re.I)
    s = nice(LEGAL.sub("", raw).strip(" -–,"), n["cf"])
    return " ".join("Eni" if w == "ENI" else w.upper() if w.upper() in UPPER else w for w in s.split(" "))


def figures(D, L, B):
    t, en = L.t, L.en
    N, K = D.graph["nodes"], D.graph["links"]
    at = {n["id"]: i for i, n in enumerate(N)}
    name = {n["id"]: OFFICES[n["id"]][0][en] if n["id"] in OFFICES else clean(n) for n in N}
    full = {**{k: v[1][en] for k, v in OFFICES.items()}, **{k: v[1].replace("Ex ", "Formerly ") if en else v[1] for k, v in NAMES.items() if len(v) > 1}}
    firms = [n for n in N if n["kind"] == "societa"]
    ateco = {r["cf"]: r["ateco"] for r in D.soe_list}              # the graph file still has the NACE 2.1 letters for some firms
    size = collections.Counter(n["branch"] for n in firms)
    heads = sorted((b for b in size if size[b] > 1), key=lambda b: (-size[b], name[b]))
    groups = [(SHORT[b][en] if b in SHORT else name[b], [n for n in firms if n["branch"] == b]) for b in heads]
    groups += [(t("Altre di primo livello", "Other first-level firms"), [n for n in firms if size[n["branch"]] == 1]),
               (t("Stato e ministeri", "State and ministries"), [n for n in N if n["kind"] != "societa"])]
    of = {n["id"]: i for i, (_, ns) in enumerate(groups) for n in ns}
    hue = {of[b]: HUE[b] for b in heads if b in HUE and b in of}
    aid = lambda ns: sum(n["esl"] for n in ns)

    def graph_data():
        nodes = []
        for n in N:
            i = n["id"]
            d = {"id": i, "l": name[i], "v": n["level"], "g": of[i], "k": KIND[n["kind"]], "b": n["branch"]}
            d.update({k: v for k, v in (("t", SHORT.get(i, ("", ""))[en]), ("u", ACRONYM.get(i)), ("f", name[i] + WITH[n["cf"]][en] if n["cf"] in WITH else full.get(i))) if v})
            if n["branch"] in HUE:
                d["h"] = HUE[n["branch"]]
            if n["n"]:
                d.update(e=n["esl"], n=n["n"], r=region(n["regione"], en), c=ateco.get(n["cf"], n["ateco"]))
            nodes.append(d)
        note = lambda raw: ". ".join(x[en] for k, x in NOTES if k in (raw or ""))
        links = [{"s": at[k["source"]], "t": at[k["target"]], "k": k["control"][0], "q": k["quota"], "x": note(k.get("note"))} for k in K]
        js = json.dumps({"nodes": nodes, "links": links}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        return f'<script type="application/json" id="xp-data">{js}</script>'

    def graph_groups():
        def column(v):                      # two decimals all the way down
            return "0" if not v else "<" + L.num(0.01, 2) if v < 0.005 else L.num(v, 2)
        tint = [hue.get(i, "slate") for i in range(len(groups))]
        return "".join(f'<li><button type="button" data-g="{i}" aria-pressed="false"><span><i style="background:var(--{tint[i]})"></i>{esc(g)}</span><span>{len(ns)}</span><span>{column(aid(ns))}</span></button></li>'
                       for i, (g, ns) in enumerate(groups))

    def graph_table():
        """The same companies as rows, for the CSV."""
        held = collections.defaultdict(list)
        for k in K:
            if k["quota"] is not None:
                held[k["target"]].append(f'{full[k["source"]] if k["source"] in OFFICES else name[k["source"]]} {L.num(k["quota"], 2)}%')
        rows = [[name[n["id"]], groups[of[n["id"]]][0], int(n["level"]), "; ".join(held[n["id"]]), float(n["esl"]), int(n["n"]), region(n["regione"], en), ateco.get(n["cf"], n["ateco"] or "")]
                for n in sorted(firms, key=lambda n: -n["esl"])]
        return B.table(t("societa-partecipate", "state-holdings"),
                       [t("Società", "Company"), t("Gruppo", "Group"), t("Livello", "Level"), t("Azionisti pubblici e quote", "Public shareholders and stakes"),
                        (t("mld €", "€bn"), 4), t("Concessioni", "Awards"), t("Regione", "Region"), "ATECO"], rows)

    xp = dict(n=len(N), links=len(K), aided=sum(n["n"] > 0 for n in firms), esl=aid(firms))
    return dict(graph_data=graph_data, graph_groups=graph_groups, graph_table=graph_table, xp=xp)
