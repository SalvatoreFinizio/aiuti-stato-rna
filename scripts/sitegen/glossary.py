"""Acronyms, defined once. Each page lists those that appear in it."""
import re

from .engine import esc

TERMS = {
    "RNA": ("RNA", "Registro Nazionale Aiuti di Stato: la banca dati pubblica degli aiuti concessi in Italia", "RNA", "National State Aid Register: the public database of aid granted in Italy"),
    "ESL": ("ESL", "Equivalente Sovvenzione Lorda: l’aiuto espresso come se fosse una sovvenzione, prima delle imposte. Per le garanzie di crisi il registro riporta l’intero importo nominale", "GGE", "Gross Grant Equivalent: the aid expressed as if it were a grant, before tax. For crisis guarantees the register records the full nominal amount"),
    "ATECO": ("ATECO", "Classificazione delle attività economiche, versione italiana della NACE Rev. 2 (C.28 macchinari, D.35 energia). Accanto al nome di una società è il settore indicato in un suo aiuto recente, non sempre l’attività principale", "ATECO", "Italian version of NACE Rev. 2, the EU classification of economic activities (C.28 machinery, D.35 energy). Next to a company’s name it is the sector recorded on one of its recent aid awards, not always its main business"),
    "MEF": ("MEF", "Ministero dell’Economia e delle Finanze", "MEF", "Ministry of Economy and Finance, the Italian Treasury"),
    "CDP": ("CDP", "Cassa Depositi e Prestiti, istituto nazionale di promozione controllato dal MEF", "CDP", "Cassa Depositi e Prestiti, the national promotional bank, controlled by the MEF"),
    "GBER": ("GBER", "General Block Exemption Regulation, Reg. UE 651/2014: esonera certe categorie di aiuto dalla notifica preventiva", "GBER", "General Block Exemption Regulation, EU Reg. 651/2014: exempts certain categories of aid from prior notification"),
    "TCTF": ("TCTF", "Temporary Crisis and Transition Framework, il quadro europeo temporaneo nato nel 2022 con la guerra in Ucraina", "TCTF", "Temporary Crisis and Transition Framework, the EU’s temporary rules introduced in 2022 with the war in Ukraine"),
    "IPCEI": ("IPCEI", "Important Projects of Common European Interest, grandi progetti coordinati tra più Stati membri", "IPCEI", "Important Projects of Common European Interest, large projects coordinated across member states"),
    "SIEG": ("SIEG", "Servizi di Interesse Economico Generale", "SGEI", "Services of General Economic Interest"),
    "GSE": ("GSE", "Gestore dei Servizi Energetici, società del MEF che eroga gli incentivi alle rinnovabili", "GSE", "Gestore dei Servizi Energetici, the MEF-owned company that pays renewable-energy incentives"),
    "INPS": ("INPS", "Istituto Nazionale della Previdenza Sociale", "INPS", "Italy’s social security institute"),
    "MACSE": ("MACSE", "Meccanismo di approvvigionamento a termine di nuova capacità di stoccaggio elettrico", "MACSE", "Forward procurement mechanism for new electricity storage capacity"),
    "CSEA": ("CSEA", "Cassa per i Servizi Energetici e Ambientali: riconosce gli sconti in bolletta alle imprese energivore", "CSEA", "Cassa per i Servizi Energetici e Ambientali: grants the energy-bill discounts to energy-intensive firms"),
    "SACE": ("SACE", "Servizi Assicurativi del Commercio Estero, società del MEF: assicura le esportazioni e garantisce i prestiti alle imprese", "SACE", "Italy’s export credit agency, owned by the MEF: it insures exports and guarantees loans to firms"),
    "PNRR": ("PNRR", "Piano Nazionale di Ripresa e Resilienza, finanziato da Next Generation EU", "PNRR", "Italy’s Recovery and Resilience Plan, funded by Next Generation EU"),
    "CAR": ("CAR", "Codice Aiuto RNA, identifica ogni misura di aiuto", "CAR", "The register’s code for each aid scheme"),
    "CPC": ("CPC", "Cooperative Patent Classification, la classificazione tecnologica dei brevetti", "CPC", "Cooperative Patent Classification, the technology classes of patents"),
    "NUTS": ("NUTS 3", "Il livello statistico europeo che in Italia corrisponde alla provincia", "NUTS 3", "The EU statistical level that corresponds to an Italian province"),
    "Orbis": ("Orbis", "Banca dati commerciale di bilanci e assetti societari, edita da Bureau van Dijk", "Orbis", "Commercial database of company accounts and ownership, published by Bureau van Dijk"),
    "BvD": ("BvD", "Bureau van Dijk, l’editore di Orbis: il codice BvD identifica ogni impresa", "BvD", "Bureau van Dijk, the publisher of Orbis: the BvD code identifies each company"),
    "PATSTAT": ("PATSTAT", "Il database statistico mondiale dei brevetti dell’Ufficio europeo dei brevetti", "PATSTAT", "The European Patent Office’s worldwide patent statistics database"),
    "DOCDB": ("DOCDB", "Famiglia brevettuale semplice: tutti i depositi della stessa invenzione nei vari Paesi", "DOCDB", "Simple patent family: all filings of the same invention across countries"),
    "IEA": ("IEA", "International Energy Agency: la sua guida alle tecnologie pulite è uno dei criteri per definire verde un brevetto", "IEA", "International Energy Agency: its guide to clean technologies is one of the criteria for calling a patent green"),
}


SLOT = "<!--acronyms-->"           # where a template wants the list; filled in when the page is finished


def fill(page, L):
    """Puts in its place the list of the acronyms that a reader can see on the page: text, charts and tables."""
    seen = re.sub(r"<[^>]+>", " ", page)
    short = lambda a: TERMS[a][2 if L.en else 0]
    here = [a for a in TERMS if re.search(rf"(?<![\w-]){re.escape(short(a))}(?![\w-])", seen)]
    rows = "".join(f"<div><dt>{esc(short(a))}</dt><dd>{esc(TERMS[a][3 if L.en else 1])}</dd></div>" for a in here)
    return page.replace(SLOT, f'<details class="gloss"><summary>{L.t("Sigle usate in questa pagina", "Acronyms used on this page")}</summary><dl>{rows}</dl></details>')
