# Aiuti di Stato in Italia — RNA 2016–2026

**Sito: https://salvatorefinizio.github.io/aiuti-stato-rna/**

Dieci anni di sostegno pubblico alle imprese italiane letti dal **Registro Nazionale Aiuti
di Stato** (RNA): **575,8 miliardi di euro** di ESL e **25,6 milioni di concessioni** tra
maggio 2016 e il 2 dicembre 2026 (128 mesi di open data; il 2026 è parziale).

Il progetto è un insieme di pagine HTML statiche, in italiano e in inglese, con i dati già dentro:
grafici, caratteri e stili sono file locali, nessuna chiamata di rete a runtime. Le pagine sono
generate da una pipeline Python a partire dai dump RNA e da alcune fonti esterne.

<sub>*English:* a static data site on ten years of Italian State aid, built from the public RNA
open-data dumps. The English version is in [`site/en/`](site/en/index.html). `scripts/` holds the
Python pipeline that produces the data and the pages, `web/` the source of the charts.</sub>

---

## Le pagine

| Pagina | Contenuto |
|---|---|
| [`index.html`](site/index.html) | Home: KPI principali e navigazione per tema |
| [`panorama.html`](site/panorama.html) | Quadro d'insieme: beneficiari, settori, obiettivi di policy |
| [`geografia.html`](site/geografia.html) | Mappa delle regioni (totale, per abitante, concentrazione, anno per anno) e delle province (totale, media per impresa) |
| [`controllate.html`](site/controllate.html) | Capitalismo di Stato: società partecipate MEF e CDP |
| [`quadro-giuridico.html`](site/quadro-giuridico.html) | Basi giuridiche UE (GBER, quadri di crisi, *de minimis*) e strumenti |
| [`green-digitale.html`](site/green-digitale.html) | Aiuti ai settori dell'energia (116,7 mld) e del digitale (34,1 mld) |
| [`innovazione.html`](site/innovazione.html) | Aiuti × brevetti: beneficiari incrociati con PATSTAT |
| [`esploratore.html`](site/esploratore.html) | Grafo interattivo delle partecipate MEF/CDP e delle catene di controllo: 246 società, sei ministeri e lo Stato |
| [`dashboard.html`](site/dashboard.html) | Le sezioni principali in una sola pagina, con metodo e fonti |

Ogni pagina esiste anche in inglese, in `site/en/`. Sotto ogni grafico ci sono i dati in tabella e il
download in CSV. Ogni capitolo ha un colore pastello per i suoi grafici; fuori dai grafici le pagine sono blu notte su bianco. Due colori hanno un significato fisso in tutto il
sito: rosso chiaro per gli aiuti di crisi, verde per energia e ambiente.

## I dati

### Fonte principale

**RNA — Registro Nazionale Aiuti di Stato**, [rna.gov.it](https://www.rna.gov.it/) · sezione
Open Data. I dump mensili stanno in `data/data_rna/` (ZIP o XML), da cui si ricavano concessioni,
beneficiari, strumenti, basi giuridiche e obiettivi. Dati pubblici, riutilizzabili con
citazione della fonte.

Grandezza chiave: **ESL** (Equivalente Sovvenzione Lorda), il valore standardizzato UE del
vantaggio economico netto per il beneficiario — non l'importo nominale erogato.

### Fonti di arricchimento

| Fonte | Uso | Nel repo? |
|---|---|---|
| **Orbis / Bureau van Dijk** (BvD ID, struttura societaria) | match dei beneficiari RNA con identificativi d'impresa; catene di controllo delle partecipate | **No** — licenza proprietaria |
| **PATSTAT** (EPO, 2026 Spring; dall'edizione Autumn 2025 vengono solo le etichette tecnologiche delle partecipate) | conteggio famiglie brevettuali e classi CPC per beneficiario | **No** — licenza EPO |
| **Eurostat NUTS 2021 (03M)**, © EuroGeographics | confini delle province | rigenerabile, vedi pipeline |
| **openpolis/geojson-italy** (CC BY 4.0) | confini delle regioni | `data/geo/` |
| **Eurostat** (PIL, giugno 2026) e **ISTAT** (popolazione, 1° gennaio 2025) | quote del PIL e valori per abitante | costanti in `scripts/sitegen/data.py` |
| Elenchi partecipazioni pubbliche (MEF, CDP) | perimetro delle società a partecipazione pubblica | `data/Quadro_Societa_Partecipate_Ministeri.csv` |

> ⚠️ **Dati licenziati non versionati.** Orbis/BvD e PATSTAT sono soggetti a licenza e
> **non sono presenti in questo repository**: né i dump grezzi, né i file di match
> (`data/firms_bvdid.csv`, `corporate_structure_*.xlsx`) — sono esclusi via `.gitignore`.
> Nel repo compaiono solo aggregati derivati (conteggi per impresa/settore/anno) nei
> datamart JSON. Per rieseguire la pipeline di innovazione serve un accesso proprio a
> Orbis e PATSTAT.

Anche i dump RNA grezzi e i CSV di lavoro restano locali (`data/*.csv`, `data/data_rna/`,
`data/nuts_sectors/`): sono pesanti e riscaricabili dalla fonte.

## Struttura del repository

```
data/             input grezzi (non versionati: CSV, dump RNA, geojson)
data/generated/   datamart JSON prodotti dagli script
scripts/          pipeline Python e generatore delle pagine        → vedi scripts/README.md
web/              sorgente dei grafici (React, Bklit UI), compilato in site/assets/
site/             output pubblicato: pagine, en/, assets/          → deploy su gh-pages
```

Le pagine sono **generate** da `scripts/build_site.py`: i testi stanno in `scripts/sitegen/templates/`,
i numeri vengono da `data/generated/`. Non vanno modificate a mano in `site/`.

## Come rigenerare

La procedura completa — ordine di esecuzione, script per script, con i tempi attesi e le
dipendenze esterne — è documentata in **[`scripts/README.md`](scripts/README.md)**.

In sintesi:

```bash
python3 scripts/parse_rna.py               # XML RNA → Parquet (solo i mesi nuovi)
python3 scripts/build_datamarts.py --firms-csv data/firms_all.csv   # → data/generated/
python3 scripts/match_bvdid.py             # aggancio a Orbis (richiede i file Orbis)
python3 scripts/enrich_nuts_nace.py        # province e settori NACE
python3 scripts/build_patstat_metrics.py   # metriche brevettuali (richiede PATSTAT)
python3 scripts/build_innovation_data.py   # datamart innovazione (richiede Orbis + PATSTAT)
python3 scripts/build_site.py              # dati e testi → tutte le pagine, italiano e inglese
```

> Gli script assumono il percorso assoluto della root del repo e leggono alcuni input molto
> grandi da percorsi locali (Dropbox). Vanno adattati prima di rieseguirli altrove.

Deploy:

```bash
git subtree push --prefix site origin gh-pages
```

## Avvertenze sull'interpretazione

- L'**ESL** non è la spesa pubblica effettiva: è il valore-aiuto stimato secondo le regole UE.
  Somme su strumenti eterogenei (contributi, garanzie, crediti d'imposta) vanno lette con cautela.
- **Garanzie di crisi.** Per le garanzie dei quadri COVID e Ucraina il registro riporta come elemento
  di aiuto l'intero importo nominale: 282,2 mld, il 49 % del totale. Nelle altre garanzie l'aiuto è in
  media il 7 % dell'importo. Le somme, le quote sul PIL e le classifiche vanno lette di conseguenza.
- La copertura del registro **cresce nei primi anni**, per via dell'avvio progressivo: 5.535
  concessioni nel 2016, 202mila nel 2017, 606mila nel 2018, 489mila nel 2019, poi da 1,5 a 6,4 milioni l'anno. I confronti
  temporali che partono dal 2016–2017 misurano in buona parte l'entrata a regime dell'RNA,
  non un aumento degli aiuti.
- Il **2026 è parziale e provvisorio**: i dati arrivano al 2 dicembre 2026 e il registro può
  aggiungere concessioni ai mesi recenti. Le serie mensili si fermano a novembre.
- **Biometano PNRR (CAR 24991).** Vale 40,7 mld, di cui 37,6 nel 2026: oltre metà dell'anno e il
  35 % del perimetro green. Gli importi (in media 76 mln a impianto) indicano che il registro
  contabilizza alla concessione l'intera tariffa incentivante di 15 anni: è un impegno
  pluriennale, non spesa del 2026. Senza, il 2026 varrebbe 36,0 mld.
- Il match RNA × Orbis avviene su **codice fiscale / partita IVA** e non è esaustivo: le
  sezioni su innovazione e partecipate coprono un sottoinsieme dei beneficiari, non il totale.
- **Attenzione ai denominatori diversi.** Le analisi che passano dall'aggancio a Orbis —
  pagina Innovazione e mappa NUTS3 in Geografia — non hanno per base il totale ma l'ESL
  dei soli beneficiari abbinati a un identificativo d'impresa: **521,8 mld** per la mappa
  (sono i 530,3 mld agganciati meno 8,5 senza provincia),
  **513,3 mld** per l'Innovazione, che esclude le ditte individuali (il loro legame con i
  brevetti poggia solo sul nome della persona). Le percentuali di quelle
  sezioni (es. «25,9 % dell'aiuto va a chi brevetta») sono calcolate su quella base, non sul
  totale. La quota non agganciata — **45,5 mld, 7,9 %** — è documentata nella pagina stessa:
  persone fisiche (24,9 mld) e altre partite IVA (20,6 mld).
- **Tutte le pagine usano la stessa finestra** (maggio 2016 – 2 dicembre 2026). Fino a luglio
  2026 i KPI si fermavano a dicembre 2025 e altri grafici a marzo 2026.
- **Alcune classificazioni sono cambiate a dicembre 2026** (tag green e digitale, obiettivi,
  lettere NACE 2.1, aggancio delle ditte individuali a Orbis): vedi `scripts/README.md`.
- **Aggancio a Orbis corretto a dicembre 2026.** Prima molte grandi imprese erano collegate a una
  loro filiale: 128 mld di aiuti finivano nella provincia sbagliata e imprese come ENI e TIM
  risultavano senza brevetti. Le versioni precedenti di mappa provinciale e pagina Innovazione
  non sono confrontabili con quelle attuali.

## Licenza e citazione

Il repository ha una **doppia licenza**, perché contiene due cose diverse:

| Cosa | Licenza | File |
|---|---|---|
| **Codice** — `scripts/`, `web/`, HTML/CSS/JS in `site/` | [MIT](LICENSE) | `LICENSE` |
| **Dati e contenuti** — `data/generated/`, grafici, analisi | [CC BY 4.0](LICENSE-DATA) | `LICENSE-DATA` |

Entrambe consentono il riuso, anche commerciale, con attribuzione.

**Dati di terzi non coperti.** Le licenze qui sopra coprono solo gli aggregati e l'analisi
prodotti da questo progetto: non concedono alcun diritto sulle fonti sottostanti. Orbis/BvD
e PATSTAT sono proprietari, non ridistribuiti, e chi volesse rieseguire quelle sezioni deve
procurarsi una licenza propria. Dettagli in [`LICENSE-DATA`](LICENSE-DATA).

Citazione suggerita:

> S. Finizio, *Aiuti di Stato in Italia 2016–2026 — elaborazione su dati RNA*,
> https://salvatorefinizio.github.io/aiuti-stato-rna/ — CC BY 4.0

Elaborazione propria su dati RNA. Il progetto non è affiliato né approvato da alcuna
amministrazione pubblica.

Un ringraziamento particolare va a Donato Di Carlo, per il supporto, interesse, e dispobilità ricevuta
