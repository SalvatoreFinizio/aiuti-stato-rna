"""Readable names for companies. The register writes the same firm in many ways
("SNAM  S.P.A.", '"STMICROELECTRONICS S.R.L."'); readers get one clean form."""
import re

# by tax code, so a name never depends on the position in a ranking
BY_CF = {
    "00811720580": "Enel", "07973780013": "Stellantis Europe (ex FCA Italy)",
    "09320630966": "Open Fiber", "06722600019": "Edison", "11459900962": "FiberCop", "02134220025": "Vercelli srl",
    "09291380153": "STMicroelectronics", "00488410010": "TIM", "11957540153": "A2A", "00397130584": "Fincantieri",
    "16234051007": "TTEP Ostiglia (ex EP)", "13271390158": "Snam", "13484950962": "Silicon Box", "00825790157": "Saipem",
    "02545900108": "Costa Crociere", "97103880585": "Poste Italiane", "16160691008": "EP Centrale Tavazzano",
    "00484960588": "Eni", "01553030337": "BYS Impianti (biometano)", "10354890963": "Acciaierie d’Italia",
    "00910070192": "Acciaieria Arvedi", "00278730825": "Grimaldi Euromed", "02489380309": "Enibioch4in Quadruvium",
    "80054330586": "CNR", "12878470157": "Fastweb", "10585551004": "Wildside", "11059130960": "CamGraPhIC",
    "04970321008": "Cattleya", "03880321009": "Lux Vide", "04639660580": "Palomar", "11636381003": "Sipario Movies",
    "05011130969": "Indiana Production", "13097601002": "Groenlandia", "06343071004": "Lotus Production", "08338170155": "Eagle Pictures",
    "04048850277": "Agriman", "02599280282": "S.E.S.A.", "00051570893": "Italiana Petroli", "07756640012": "Sorgenia",
    "00136440922": "Saras", "02403240399": "Unigrà", "02641440215": "Agrival",
}
# the patent files carry no tax code (and cut long names), so these are keyed by name
BY_NAME = {
    "UNIVERSITA' DEGLI STUDI DI BARI": "Università di Bari", "UNIVERSITA' DEGLI STUDI DI PADOVA": "Università di Padova",
    "UNIVERSITA' DEGLI STUDI DI GENOVA": "Università di Genova", "UNIVERSITA' DEGLI STUDI DI MILANO - BICO": "Università di Milano-Bicocca",
    "SACMI COOPERATIVA MECCANICI IMOLA SOCIET": "SACMI Imola", "I.M.A. INDUSTRIA MACCHINE AUTOMATICHE S.": "IMA",
    "S.I.R. S.R.L. - SOCIETA' ITALIANA RESIST": "S.I.R. srl", "SIR S.P.A.": "SIR spa", "RINA CONSULTING - CENTRO SVILUPPO MATERI": "Rina Consulting CSM",
    "BETA TLC S.P.A. IN LIQUIDAZIONE": "Beta TLC", "DE' LONGHI APPLIANCES S.R.L.": "De’ Longhi Appliances", "PIAGGIO S.R.L.": "Piaggio srl", "PIAGGIO & C. S.P.A": "Piaggio & C. spa",
    "G.D S.P.A.": "G.D", "CONSIGLIO NAZIONALE DELLE RICERCHE": "CNR", "TELECOM ITALIA S.P.A": "TIM", "CRF SOCIETA' CONSORTILE PER AZIONI O IN": "Centro Ricerche Fiat (CRF)",
    "FERRARI F.LLI LUNELLI S.P.A (IN BREVE FE": "Ferrari F.lli Lunelli", "IBSA FARMACEUTICI ITALIA S.R.L.": "IBSA Farmaceutici Italia", "OSRAM S.P.A. - SOCIETA' RIUNITE OSRAM ED": "Osram", "SAES GETTERS S.P.A.": "SAES Getters",
    "FPT INDUSTRIAL S.P.A. O, PER ESTESO, FIA": "FPT Industrial", "GE AVIO S.R.L.": "GE Avio", "AGC BIOLOGICS S.P.A.": "AGC Biologics",
    "A.G. F.LLI ROBERTO DI PIERO & C. SAS": "A.G. F.lli Roberto di Piero", "HEIDELBERG MATERIALS ITALIA CEMENTI S.P.": "Heidelberg Materials Italia Cementi",
    "COELUX - S.R.L.": "CoeLux", "E-NOVIA S.P.A.": "e-Novia", "FPT INDUSTRIE S.P.A.": "FPT Industrie", "GLAXOSMITHKLINE VACCINES S.R.L.": "GlaxoSmithKline Vaccines",
    "TECNOMAGNETE S.R.L.- IN LIQUIDAZIONE": "Tecnomagnete", "SORIN GROUP ITALIA SRL": "Sorin Group Italia", "SISVEL TECHNOLOGY SRL": "Sisvel Technology",
    "G.E.M. ELETTRONICA": "GEM Elettronica", "BTX ITALIAN RETAIL AND BRANDS": "BTX Italian Retail and Brands", "REITHERA": "ReiThera", "SDA EXPRESS COURIER": "SDA Express Courier",
    "FERROVIE DELLO STATO": "Ferrovie dello Stato Italiane", "MPS FIDUCIARIA": "Monte Paschi Fiduciaria", "LNG SHIPPING": "LNG Shipping", "S.A.L.P.": "SALP", "INDUSTRIA ITALIANA AUTOBUS (ORA MENARINI)": "Menarini (ex Industria Italiana Autobus)", "AREXPO (ORA PRINCIPIA)": "Principia (ex Arexpo)", "INTERPORTO TOSCANO A. VESPUCCI LIVORNO G": "Interporto Toscano Vespucci", "TERNA - RETE ELETTRICA NAZIONALE": "Terna",
}
KEEP = ("A2A AMCO ANAS ANSF ARTI BYS CDP CFI CNH CNR CNT CONI CRF CSEA CTC ENAC ENAV ENEA EP EPP EUR FCA FS GSE IBM ICE IMA INAIL INPS IPZS ISAB "
        "ISMEA ITA MEF MFE MPS MPS NTT OMB PMI RAI RAM RFI SACE SACMI SESA SFIR SGI SIMEST SIR SISAL SOGEI SOSE STM TIM TTEP UBI II III IV BT ENERGIA").split()
KEEP = set(KEEP) - {"ENERGIA"}
SMALL = {"di", "del", "dello", "della", "delle", "degli", "dei", "e", "per", "a", "al", "in", "la", "il", "lo", "da", "con", "su", "ed", "and", "of"}
FIX = {"Stmicroelectronics": "STMicroelectronics", "Societa'": "Società", "Universita'": "Università", "Attivita'": "Attività", "Pagopa": "PagoPA", "So.g.i.n.": "Sogin",
       "Enel x": "Enel X", "D'italia": "d’Italia", "Dell'": "dell’", "L'": "l’", "D'": "d’", "Wisco": "WISCO", "Fibercop": "FiberCop", "Italgas": "Italgas", "Wass ": "WASS ", "PagoPa": "PagoPA", "Ids Airnav": "IDS AirNav",
       "Ales - Arte Lavoro e Servizi": "Ales", "Fstechnology": "FSTechnology", "Leonardo Cae": "Leonardo CAE", "Pubblicita": "Pubblicità", "Mlk ": "MLK ", "Itsart": "ITsART",
       "Enipower": "EniPower", "G.imm.astor": "G.Imm. Astor", "M.t. Manifattura": "MT Manifattura", "Italico S.s.d.a.r.l": "Italico", "per I Servizi di Telefonia Mob": "per i Servizi di Telefonia Mobile", "Greenit": "GreenIT"}
LEGAL = re.compile(r"[\s,\-–]*(\bin liquidazione\b|\bs\.?\s?p\.?\s?a\b\.?|\bs\.?\s?r\.?\s?l\b\.?|\bs\.?\s?c\.?\s?a\.?\s?r\.?\s?l\b\.?|\bsoc(iet[aà]'?)? a responsabilit[aà]'? limitata\b|\bsocieta' per azioni\b|\bn\.?v\b\.?|\bscarl\b|\ba socio unico\b)[\s,\.]*$", re.I)


# One tax code, two companies: the register files Enel Produzione under Enel's. Said wherever the amount is shown.
WITH = {"00811720580": (" (con Enel Produzione)", " (with Enel Produzione)")}


def english(name, en):
    return name.replace("(biometano)", "(biomethane)").replace("(ex ", "(formerly ") if en else name


def nice(raw, cf=None):
    if cf in BY_CF:
        return BY_CF[cf]
    if str(raw).strip().upper() in BY_NAME:
        return BY_NAME[str(raw).strip().upper()]
    s = re.sub(r"\s+", " ", str(raw)).strip(" \"'.,")
    for _ in range(3):
        t = LEGAL.sub("", s).strip(" -–,\"")
        if t == s or not t:
            break
        s = t
    words = []
    for i, w in enumerate(s.split(" ")):
        core = w.strip(".,()")
        if core.upper() in KEEP:
            words.append(w.upper())
        elif core.isupper() or core.istitle() or core.islower():
            lw = w.lower()
            words.append(lw if i and lw in SMALL else "-".join(p[:1].upper() + p[1:] for p in lw.split("-")))
        else:
            words.append(w)
    s = " ".join(words)
    s = re.sub(r"(\()(\w)", lambda m: m.group(1) + m.group(2).upper(), s)
    s = re.sub(r"(['’])(\w)", lambda m: "’" + (m.group(2).upper() if len(m.group(0)) else m.group(2)), s)
    for a, b in FIX.items():
        s = s.replace(a, b)
    return s
