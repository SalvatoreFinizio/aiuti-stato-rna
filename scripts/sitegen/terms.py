"""Category labels in both languages: {key in the data: (Italian, English)}."""
INSTR = {
    "GUARANTEE": ("Garanzie", "Guarantees"), "GRANT": ("Sovvenzioni", "Direct grants"), "TAX_CREDIT": ("Crediti d’imposta", "Tax credits"),
    "RISK_FINANCE": ("Finanziamento del rischio", "Risk finance"), "LOAN": ("Prestiti", "Loans"),
    # names used inside the Sankey and the per-firm file
    "Garanzia": ("Garanzie", "Guarantees"), "Sovvenzione": ("Sovvenzioni", "Direct grants"), "Credito d'imposta": ("Crediti d’imposta", "Tax credits"),
    "Finanz. rischio": ("Finanziamento del rischio", "Risk finance"), "Prestito": ("Prestiti", "Loans"),
}
LEGAL = {
    "COVID_TF": ("Quadro temporaneo COVID-19", "COVID-19 Temporary Framework"), "UKRAINE_TF": ("Quadro di crisi Ucraina (TCTF)", "Ukraine crisis framework (TCTF)"),
    "OTHER_NOTIFIED": ("Altri aiuti notificati", "Other notified aid"), "GBER": ("Esenzione per categoria (GBER)", "Block exemption (GBER)"),
    "DE_MINIMIS": ("De minimis", "De minimis"), "SIEG": ("Interesse economico generale (SIEG)", "General economic interest (SGEI)"),
}
LEGAL_SHORT = {
    "COVID_TF": ("Quadro COVID", "COVID framework"), "UKRAINE_TF": ("Quadro Ucraina", "Ukraine framework"), "OTHER_NOTIFIED": ("Altri notificati", "Other notified"),
    "GBER": ("GBER", "GBER"), "DE_MINIMIS": ("De minimis", "De minimis"), "SIEG": ("SIEG", "SGEI"),
    "Quadro COVID": ("Quadro COVID", "COVID framework"), "Quadro Ucraina": ("Quadro Ucraina", "Ukraine framework"), "Altri notificati": ("Altri notificati", "Other notified"),
    "De minimis": ("De minimis", "De minimis"),
}
CRISIS = {"COVID_TF", "UKRAINE_TF", "Quadro COVID", "Quadro Ucraina", "Risposta alle crisi"}
MACRO = {
    "Risposta alle crisi": ("Risposta alle crisi", "Crisis response"), "Ambiente ed energia": ("Ambiente ed energia", "Environment and energy"),
    "Imprese, innovazione, digitale": ("Imprese, innovazione, digitale", "Business, innovation, digital"),
    "Coesione territoriale e calamità": ("Coesione territoriale e calamità", "Regional cohesion and disasters"),
    "Lavoro e capitale umano": ("Lavoro e capitale umano", "Jobs and training"), "Settoriale e residuo": ("Settoriale e residuo", "Sectoral and other"),
    "Cultura, sport e servizi (SIEG)": ("Cultura, sport e servizi (SIEG)", "Culture, sport and services (SGEI)"),
}
CHAIN = {
    "Diretta MEF": ("Partecipate dirette del MEF", "Held directly by the MEF"), "Gruppo CDP": ("Gruppo CDP", "CDP group"),
    "Mista (MEF + CDP)": ("Quote miste MEF e CDP", "Mixed MEF and CDP stakes"), "Grandi gruppi (capofila)": ("Partecipate dei grandi gruppi", "Companies held by the large groups"),
    "Altri Ministeri": ("Altri ministeri", "Other ministries"),
}
SECTOR = {
    "Manifattura": "Manufacturing", "Commercio": "Trade", "Energia": "Energy", "Servizi": "Services", "Costruzioni": "Construction", "Turismo": "Tourism",
    "Trasporti": "Transport", "ICT/Media": "ICT and media", "Altri": "Other", "Sanità": "Health", "Agricoltura": "Agriculture",
    "Energia elettrica e gas": "Electricity and gas", "Commercio all'ingrosso": "Wholesale", "Commercio al dettaglio": "Retail", "Prodotti in metallo": "Metal products",
    "Holding e direzione aziendale": "Holdings and head offices", "Ristorazione": "Restaurants and bars", "Costruzione di edifici": "Building construction",
    "Industrie alimentari": "Food products", "Costruzioni specializzate": "Specialised construction", "Macchinari e apparecchi": "Machinery",
    "Alberghi e alloggio": "Hotels", "Trasporto terrestre": "Land transport", "Metallurgia": "Basic metals", "Commercio autoveicoli": "Motor vehicle trade",
    "Attività immobiliari": "Real estate",
    # labels of the patent files
    "Abbigliamento": "Clothing", "Agenzie viaggio": "Travel agencies", "Alimentari": "Food products", "Alloggio": "Hotels", "Altre attività prof.": "Other professional services",
    "Altre manifatture": "Other manufacturing", "Altri mezzi trasporto": "Other transport equipment", "Altri servizi": "Other services", "App. elettriche": "Electrical equipment",
    "Architettura/ingegneria": "Architecture and engineering", "Associazioni": "Associations", "Autoveicoli": "Motor vehicles", "Bevande": "Beverages", "Carta": "Paper",
    "Chimica": "Chemicals", "Cinema/audiovisivo": "Film and TV", "Coke/raffinazione": "Coke and refining", "Costruz. edifici": "Building construction",
    "Costruz. specializzate": "Specialised construction", "Direzione/consulenza": "Head offices and consulting", "Editoria": "Publishing", "Elettronica/ottica": "Electronics and optics",
    "Energia elettrica/gas": "Electricity and gas", "Farmaceutica": "Pharmaceuticals", "Gomma/plastica": "Rubber and plastics", "Immobiliare": "Real estate",
    "Ingegneria civile": "Civil engineering", "Istruzione": "Education", "Legno": "Wood", "Macchinari": "Machinery", "Magazzinaggio/logistica": "Warehousing and logistics",
    "Minerali non metalliferi": "Non-metallic minerals", "Mobili": "Furniture", "Noleggio/leasing": "Rental and leasing", "Pelle/calzature": "Leather and footwear",
    "Pesca": "Fishing", "Pubblica amministrazione": "Public administration", "Ricerca e sviluppo": "Research and development", "Rifiuti": "Waste",
    "Riparaz./install. macchine": "Machine repair and installation", "Riparazioni": "Repairs", "Servizi alle imprese": "Business services", "Servizi edifici": "Building services",
    "Servizi finanziari": "Financial services", "Servizi informativi": "Information services", "Software/IT": "Software and IT", "Sport/intrattenimento": "Sport and entertainment",
    "Stampa": "Printing", "Telecomunicazioni": "Telecommunications", "Tessile": "Textiles", "Trasporto marittimo": "Shipping",
}
SECTOR_IT = {                      # abbreviations of the patent files, spelled out
    "Alimentari": "Industrie alimentari", "Altre attività prof.": "Altre attività professionali", "Altri mezzi trasporto": "Altri mezzi di trasporto", "App. elettriche": "Apparecchiature elettriche",
    "Architettura/ingegneria": "Architettura e ingegneria", "Cinema/audiovisivo": "Cinema e audiovisivo", "Coke/raffinazione": "Coke e raffinazione",
    "Costruz. edifici": "Costruzione di edifici", "Costruz. specializzate": "Costruzioni specializzate", "Direzione/consulenza": "Direzione aziendale e consulenza",
    "Elettronica/ottica": "Elettronica e ottica", "Energia elettrica/gas": "Energia elettrica e gas", "Gomma/plastica": "Gomma e plastica",
    "Magazzinaggio/logistica": "Magazzinaggio e logistica", "Noleggio/leasing": "Noleggio e leasing", "Pelle/calzature": "Pelle e calzature",
    "Riparaz./install. macchine": "Riparazione di macchine", "Servizi edifici": "Servizi per edifici", "Software/IT": "Software e informatica",
    "Sport/intrattenimento": "Sport e intrattenimento", "ICT/Media": "ICT e media", "Agenzie viaggio": "Agenzie di viaggio",
}
TECH = {
    "Semiconduttori": "Semiconductors", "Aeronautica": "Aeronautics", "Polimeri": "Polymers", "Turbine": "Turbines", "Misura e analisi": "Measurement",
    "Cantieristica navale": "Shipbuilding", "Ricarica elettrica": "EV charging", "Radar e satelliti": "Radar and satellites", "Informatica": "Computing",
    "Infrastrutture stradali": "Road infrastructure", "Servizi digitali": "Digital services", "Strumenti da laboratorio": "Laboratory instruments",
    "Serramenti": "Doors and windows", "Sedili veicoli": "Vehicle seats",
}
CONC = {                           # short names of the granting bodies
    "MedioCredito Centrale SpA": "Mediocredito Centrale", "SACE SpA": "SACE", "GSE — Gestore Servizi Energetici SpA": "GSE", "Invitalia SpA": "Invitalia",
    "Terna SpA": "Terna", "CSEA — Cassa Servizi Energetici e Ambientali": "CSEA", "Infratel Italia SpA": "Infratel",
}
MEASURES = {                       # the biggest schemes, by register code (CAR)
    "12627": ("Fondo di garanzia PMI, COVID-19", "SME Guarantee Fund, COVID-19"), "16978": ("Garanzia Italia, SACE", "Garanzia Italia, SACE"),
    "24991": ("Biometano PNRR, GSE", "Recovery Plan biomethane, GSE"), "18730": ("Fondo di garanzia PMI, modifica 2021", "SME Guarantee Fund, 2021 amendment"),
    "24682": ("Garanzia SupportItalia, SACE", "SupportItalia guarantee, SACE"), "16615": ("Fondo di garanzia PMI, proroga", "SME Guarantee Fund, extension"),
    "15884": ("Fondo di garanzia PMI, sezione speciale", "SME Guarantee Fund, special section"), "24646": ("Garanzie a PMI e mid-cap, Ucraina", "SME and mid-cap guarantee, Ukraine"),
    "12527": ("Mercato della capacità, Terna", "Capacity market, Terna"), "20177": ("Misure fiscali automatiche COVID-19", "Automatic COVID-19 tax measures"),
    "19754": ("Esenzioni e crediti d’imposta COVID-19", "COVID-19 tax exemptions and credits"),
}


def pick(table, key, en):
    v = table.get(key)
    return key if v is None else v[1] if en else v[0]


def sector(name, en):
    return SECTOR.get(name, name) if en else SECTOR_IT.get(name, name).replace("'", "’")


def via(s, en):
    """Who holds the stake: 'via CDP Equity' -> 'CDP Equity'."""
    s = (s or "").replace("I Livello — Diretta MEF", "MEF").replace("I Livello — Mista MEF+CDP", "MEF and CDP" if en else "MEF e CDP")
    s = s[4:] if s.startswith("via ") else s
    long = {"Min. Agricoltura": ("Ministero dell’Agricoltura", "Ministry of Agriculture"), "Min. Cultura": ("Ministero della Cultura", "Ministry of Culture"),
            "Min. Difesa": ("Ministero della Difesa", "Ministry of Defence"), "Min. Infrastrutture (MIT)": ("Ministero delle Infrastrutture", "Ministry of Infrastructure"),
            "ENEL": ("Enel", "Enel"), "ENI": ("Eni", "Eni"), "Mercitalia Logistics": ("FS Logistix", "FS Logistix")}
    return long[s][1 if en else 0] if s in long else s


# ── CATEGORY COLOURS ─────────────────────────────────────────────────────────
# Names are the variables of site.css. A category has the same colour in every chart. Red is crisis aid, green is energy and
# environment, and neither is used for anything else. The order of each list is the order in the stacked columns: neighbours
# stay apart in normal vision (OKLab distance of 15 or more) and for colour-blind readers (7 or more, simulated protanopia and
# deuteranopia), also where a layer is too thin to be seen. Check again before changing an order or a colour. Pastels are faint on white, so values are always printed too.
def _c(**kw):
    return {k: f"var(--{v})" for k, v in kw.items()}


MACRO_C = {"Risposta alle crisi": "var(--red)", "Imprese, innovazione, digitale": "var(--blue)", "Coesione territoriale e calamità": "var(--yellow)", "Cultura, sport e servizi (SIEG)": "var(--sky)",
           "Lavoro e capitale umano": "var(--orange)", "Settoriale e residuo": "var(--violet)", "Ambiente ed energia": "var(--green)"}
INSTR_C = _c(GRANT="blue", GUARANTEE="yellow", TAX_CREDIT="violet", RISK_FINANCE="orange", LOAN="sky")
INSTR_C |= {name: INSTR_C[k] for name, k in (("Garanzia", "GUARANTEE"), ("Sovvenzione", "GRANT"), ("Credito d'imposta", "TAX_CREDIT"), ("Finanz. rischio", "RISK_FINANCE"), ("Prestito", "LOAN"))}
LEGAL_C = _c(COVID_TF="red", UKRAINE_TF="red", OTHER_NOTIFIED="blue", GBER="yellow", DE_MINIMIS="violet", SIEG="orange")
LEGAL_C |= {name: LEGAL_C[k] for name, k in (("Quadro COVID", "COVID_TF"), ("Quadro Ucraina", "UKRAINE_TF"), ("Altri notificati", "OTHER_NOTIFIED"), ("De minimis", "DE_MINIMIS"))}
CHAIN_C = {"Diretta MEF": "var(--violet)", "Grandi gruppi (capofila)": "var(--yellow)", "Gruppo CDP": "var(--blue)", "Mista (MEF + CDP)": "var(--pink)", "Altri Ministeri": "var(--sky)"}
