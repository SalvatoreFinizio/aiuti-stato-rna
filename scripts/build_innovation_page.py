#!/usr/bin/env python3
import json, pathlib
ROOT = pathlib.Path("/Users/salvatorefinizio/Library/CloudStorage/OneDrive-LondonSchoolofEconomics/aiuti_stato")
data = json.loads((ROOT/"data/generated/innovation.json").read_text())
geo  = json.loads((ROOT/"data/generated/nuts3_paths.json").read_text())
m = data["meta"]
byyear = data.get("by_year")  # optional {year: n_families}

def it(n, dec=0):
    """Italian number formatting: 1.234,5"""
    return f"{n:,.{dec}f}".replace(",", "\x00").replace(".", ",").replace("\x00", ".")

TIME_SECTION = ""
TIME_DATA = "null"
if byyear:
    TIME_DATA = json.dumps(byyear, separators=(",",":"))
    TIME_SECTION = '''
  <section id="iv-time">
    <div class="sec-hd">
      <h2>⑤ L'innovazione nel tempo</h2>
      <span class="sec-note">Famiglie brevettuali delle imprese beneficiarie · per anno di primo deposito</span>
    </div>
    <div class="card">
      <div class="card-title">Famiglie brevettuali per anno di primo deposito (earliest filing year)</div>
      <div class="card-sub">Solo imprese che hanno ricevuto aiuti di Stato · fonte: PATSTAT TLS201</div>
      <div class="chart-h" style="height:340px;"><canvas id="ivTimeChart"></canvas></div>
    </div>
    <p class="note" style="max-width:900px;">Il deposito dei brevetti precede in gran parte il periodo degli aiuti registrati nell'RNA: misura la <em>propensione a innovare</em> delle imprese aiutate, non un effetto causale dell'aiuto. <strong>Il calo dopo il 2021</strong> riflette il ritardo di pubblicazione dei brevetti (le domande più recenti non sono ancora tutte nei dati PATSTAT), non una flessione reale.</p>
  </section>'''

# ── ⑥ Imprese di Stato (SOE patents) — rendered if data["soe"] present ──
soe = data.get("soe")
SOE_SECTION = ""; SOE_DATA = "null"; SOE_NAV = ""
if soe:
    SOE_DATA = json.dumps(soe, ensure_ascii=False, separators=(",", ":"))
    SOE_NAV = '<a href="#iv-soe">⑥ Imprese di Stato</a>'
    nf = f"{soe['meta']['n_families']:,}".replace(",", "."); ne = soe['meta']['n_entities']
    trends_card = ('''
    <div class="card" style="margin-top:12px;">
      <div class="card-title">I brevetti delle imprese di Stato nel tempo</div>
      <div class="card-sub">Famiglie brevettuali per anno di primo deposito · fonte PATSTAT TLS201</div>
      <div class="chart-h" style="height:300px;"><canvas id="ivSoeTimeChart"></canvas></div>
    </div>''' if soe.get("by_year") else "")
    SOE_SECTION = ('''
  <section id="iv-soe">
    <div class="sec-hd"><h2>⑥ I brevetti delle imprese di Stato</h2><span class="sec-note">società a controllo pubblico · ''' + nf + ''' famiglie</span></div>
    <p class="note" style="margin:0 0 16px;max-width:880px;">L'innovazione pubblica è <strong>concentratissima</strong>: tra i beneficiari a controllo statale solo <strong>''' + str(ne) + ''' imprese</strong> detengono brevetti, e una sola — <strong>STMicroelectronics</strong> (microelettronica, partecipata MEF) — vale circa l'80% delle famiglie. Seguono i campioni industriali strategici: Leonardo (difesa e spazio), Versalis/ENI (chimica), Ansaldo Energia (turbine), Enel, Fincantieri.</p>
    <div class="card">
      <div class="card-title">I maggiori detentori di brevetti tra le imprese di Stato</div>
      <div class="card-sub">Famiglie brevettuali · accanto a ogni barra, la <span style="color:var(--teal);">tecnologia principale</span> dell'impresa (sottoclasse <abbr title="Cooperative Patent Classification">CPC</abbr> più frequente · fonte PATSTAT)</div>
      <div class="chart-h" style="height:440px;"><canvas id="ivSoeFirmChart"></canvas></div>
    </div>''' + trends_card + '''
  </section>''')

# ── ⑦⑧⑨ PATSTAT metrics (green / market coverage / public-research collaboration)
# Rendered only when build_patstat_metrics.py has run. To drop the feature,
# delete this block and the %%PATSECTIONS%% / %%PATNAV%% / %%PATDATA%% markers.
pat = m.get("pat")
PAT_SECTIONS = ""; PAT_NAV = ""; PAT_DATA = "null"
if pat and data.get("green_year"):
    PAT_DATA = json.dumps({"m": pat, "year": data["green_year"],
                           "top": data["green_top"], "gint": data["green_int"],
                           "sec": data["green_sectors"],
                           "collab": data["collab_top"], "cint": data["collab_int"]},
                          ensure_ascii=False, separators=(",", ":"))
    PAT_NAV = ('<a href="#iv-green">⑦ Verdi</a><a href="#iv-scope">⑧ Portata</a>'
               '<a href="#iv-collab">⑨ Ricerca pubblica</a>')
    ratio = pat["green"] / pat["dirty"] if pat["dirty"] else 0
    d10 = pat["size_dist"].get("10+", 0)
    PAT_SECTIONS = f'''
  <!-- ⑦ BREVETTI VERDI -->
  <section id="iv-green">
    <div class="sec-hd"><h2>⑦ I brevetti verdi dei beneficiari</h2><span class="sec-note">famiglie classificate cleantech · PATSTAT layer c</span></div>
    <p class="note" style="margin:0 0 16px;max-width:880px;">Una famiglia è <strong>verde</strong> se ricade nella <em>IEA Clean Energy Technology Guide</em> oppure porta un'etichetta <em>Clean</em> nella classificazione EnergyEnv (elettricità pulita, trasporto pulito, altre tecnologie pulite). È <strong>fossile</strong> se ricade nelle etichette <em>Dirty</em> o nell'approvvigionamento di combustibili fossili. Le due categorie non si escludono: una famiglia può portarle entrambe.</p>
    <div class="kpi-row" style="margin-bottom:22px;">
      <div class="kpi"><div class="kpi-label">Famiglie verdi</div><div class="kpi-val">{it(pat['green_pct'],1)} %</div><div class="kpi-sub">{it(pat['green'])} su {it(pat['n_fam'])} famiglie</div></div>
      <div class="kpi"><div class="kpi-label">Di cui cleantech <abbr title="International Energy Agency">IEA</abbr></div><div class="kpi-val">{it(pat['iea'])}</div><div class="kpi-sub">tecnologie della guida IEA</div></div>
      <div class="kpi"><div class="kpi-label">Famiglie fossili</div><div class="kpi-val">{it(pat['dirty_pct'],1)} %</div><div class="kpi-sub">{it(pat['dirty'])} famiglie</div></div>
      <div class="kpi"><div class="kpi-label">Rapporto verde / fossile</div><div class="kpi-val">{it(ratio,1)} ×</div><div class="kpi-sub">{it(pat['adapt'])} famiglie di adattamento</div></div>
    </div>
    <div class="card" style="margin-bottom:12px;">
      <div class="card-title">La quota verde nel tempo</div>
      <div class="card-sub">Quota delle famiglie <span style="color:var(--teal);">verdi</span> e delle <span style="color:#7F5330;">fossili</span> sul totale depositato in ciascun anno · anno di primo deposito</div>
      <div class="chart-h" style="height:300px;"><canvas id="ivGreenTimeChart"></canvas></div>
    </div>
    <div class="g2">
      <div class="card">
        <div class="card-title">Chi deposita più brevetti verdi</div>
        <div class="card-sub">Prime 15 imprese per <strong>numero</strong> di famiglie verdi · vince chi ha il portafoglio più grande</div>
        <div class="chart-h" style="height:380px;"><canvas id="ivGreenFirmChart"></canvas></div>
      </div>
      <div class="card">
        <div class="card-title">Chi è più specializzato nel verde</div>
        <div class="card-sub">Prime 15 imprese per <strong>quota</strong> di famiglie verdi sul proprio portafoglio · almeno 100 famiglie · in etichetta il numero di famiglie verdi</div>
        <div class="chart-h" style="height:380px;"><canvas id="ivGreenIntChart"></canvas></div>
      </div>
    </div>
    <div class="card" style="margin-top:12px;">
      <div class="card-title">Quanto è verde ogni settore</div>
      <div class="card-sub">Quota di famiglie verdi sul portafoglio del settore · <abbr title="Classificazione delle Attività Economiche">ATECO</abbr> con almeno 500 famiglie · in etichetta il numero di famiglie verdi</div>
      <div class="chart-h" style="height:340px;"><canvas id="ivGreenSectChart"></canvas></div>
    </div>
    <p class="note" style="margin-top:12px;max-width:900px;">Da leggere accanto agli <a href="./green-digitale.html" style="color:var(--teal);">aiuti green</a>: l'aiuto classificato green vale il 13,0% dell'<abbr title="Equivalente Sovvenzione Lorda">ESL</abbr>, mentre solo il {it(pat['green_pct'],1)}% delle famiglie brevettuali dei beneficiari è verde. Il perimetro degli aiuti e quello dei brevetti misurano cose diverse — spesa erogata contro invenzioni protette — ma lo scarto indica che l'aiuto green non si concentra sulle imprese che brevettano tecnologie pulite.</p>
  </section>

  <!-- ⑧ PORTATA INTERNAZIONALE -->
  <section id="iv-scope">
    <div class="sec-hd"><h2>⑧ La portata delle invenzioni</h2><span class="sec-note">domande per famiglia · copertura di mercato</span></div>
    <p class="note" style="margin:0 0 16px;max-width:880px;">Una famiglia <abbr title="Documentation Database — famiglia semplice EPO">DOCDB</abbr> raccoglie tutti i depositi della stessa invenzione nei vari paesi. Il <strong>numero di domande per famiglia</strong> è il proxy standard del valore atteso: proteggere un'invenzione in sei giurisdizioni costa molto più che depositarla solo in Italia, e si fa solo quando ci si aspetta un mercato. Conta le invenzioni, non i depositi.</p>
    <div class="kpi-row" style="margin-bottom:22px;">
      <div class="kpi"><div class="kpi-label">Domande per famiglia</div><div class="kpi-val">{it(pat['avg_size'],1)}</div><div class="kpi-sub">{it(pat['n_appln'])} domande · {it(pat['n_fam'])} famiglie</div></div>
      <div class="kpi"><div class="kpi-label">Famiglie multi-deposito</div><div class="kpi-val">{it(pat['multi_pct'],1)} %</div><div class="kpi-sub">{it(pat['multi'])} con 2+ domande</div></div>
      <div class="kpi"><div class="kpi-label">Deposito singolo</div><div class="kpi-val">{it(100-pat['multi_pct'],1)} %</div><div class="kpi-sub">{it(pat['size_dist'].get('1',0))} famiglie in un solo paese</div></div>
      <div class="kpi"><div class="kpi-label">Portata ampia</div><div class="kpi-val">{it(d10)}</div><div class="kpi-sub">famiglie con 10+ domande</div></div>
    </div>
    <div class="card">
      <div class="card-title">Distribuzione delle famiglie per numero di domande</div>
      <div class="card-sub">Famiglie brevettuali dei beneficiari · fonte PATSTAT TLS201</div>
      <div class="chart-h" style="height:280px;"><canvas id="ivScopeChart"></canvas></div>
    </div>
  </section>

  <!-- ⑨ COLLABORAZIONE CON LA RICERCA PUBBLICA -->
  <section id="iv-collab">
    <div class="sec-hd"><h2>⑨ Collaborazione con la ricerca pubblica</h2><span class="sec-note">famiglie co-depositate · settore del richiedente PATSTAT</span></div>
    <p class="note" style="margin:0 0 16px;max-width:880px;">Una famiglia è <strong>co-depositata</strong> quando porta più di un richiedente, e <strong>con ricerca pubblica</strong> quando almeno uno di essi è classificato da PATSTAT come università, ospedale o ente pubblico di ricerca. Nella classifica sono esclusi università, politecnici, istituti e ospedali: per loro il co-deposito con la ricerca pubblica è una tautologia, non una collaborazione. Restano le fondazioni di ricerca private, che collaborano davvero.</p>
    <div class="kpi-row" style="margin-bottom:22px;">
      <div class="kpi"><div class="kpi-label">Famiglie co-depositate</div><div class="kpi-val">{it(pat['coappl_pct'],1)} %</div><div class="kpi-sub">{it(pat['coappl'])} con 2+ richiedenti</div></div>
      <div class="kpi"><div class="kpi-label">Con ricerca pubblica</div><div class="kpi-val">{it(pat['pubcollab_pct'],1)} %</div><div class="kpi-sub">{it(pat['pubcollab'])} famiglie</div></div>
      <div class="kpi"><div class="kpi-label">Quota dei co-depositi</div><div class="kpi-val">{it(pat['pubcollab']/pat['coappl']*100,1)} %</div><div class="kpi-sub">dei co-depositi coinvolge la ricerca pubblica</div></div>
      <div class="kpi"><div class="kpi-label">Deposito singolo</div><div class="kpi-val">{it(100-pat['coappl_pct'],1)} %</div><div class="kpi-sub">un solo richiedente</div></div>
    </div>
    <div class="g2">
      <div class="card">
        <div class="card-title">Chi collabora di più</div>
        <div class="card-sub">Primi 15 beneficiari per <strong>numero</strong> di famiglie co-depositate con la ricerca pubblica · almeno 10 famiglie</div>
        <div class="chart-h" style="height:390px;"><canvas id="ivCollabChart"></canvas></div>
      </div>
      <div class="card">
        <div class="card-title">Per chi la collaborazione è la regola</div>
        <div class="card-sub">Primi 15 beneficiari per <strong>quota</strong> di famiglie co-depositate con la ricerca pubblica · almeno 25 famiglie e 5 co-depositi · in etichetta il numero di famiglie</div>
        <div class="chart-h" style="height:390px;"><canvas id="ivCollabIntChart"></canvas></div>
      </div>
    </div>
  </section>'''

TPL = r'''<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Innovazione — Aiuti di Stato · RNA</title>
  <meta name="description" content="L'aiuto di Stato raggiunge chi innova? I beneficiari incrociati con i loro brevetti (PATSTAT): imprese, settori e geografia dell'innovazione.">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,300;9..40,400;9..40,500&family=DM+Mono:wght@400&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="assets/news.css">
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
  <style>
    #iv-metric .n3btn{font-size:12px;color:var(--muted);background:none;border:1px solid var(--border);border-radius:4px;padding:6px 13px;cursor:pointer;min-height:32px;transition:color .15s,border-color .15s,background .15s;}
    #iv-metric .n3btn:hover{color:var(--text);border-color:var(--dim);}
    #iv-metric .n3btn.n3-active{color:#fff;background:var(--teal);border-color:var(--teal);}
    .split-bar{display:flex;height:34px;border-radius:5px;overflow:hidden;border:1px solid var(--border);font-size:11px;font-family:var(--mono);}
    .split-bar > div{display:flex;align-items:center;justify-content:center;color:#fff;white-space:nowrap;}
  </style>
</head>
<body>

<div class="subnav-wrap">
  <div class="wrap subnav">
    <a class="page-back" href="./index.html">← Tutti i temi</a>
    <nav class="subnav-links" aria-label="Navigazione temi">
      <a href="./panorama.html">Panorama</a>
      <a href="./geografia.html">Geografia</a>
      <a href="./controllate.html">Controllate di Stato</a>
      <a href="./quadro-giuridico.html">Quadro giuridico</a>
      <a href="./green-digitale.html">Green &amp; digitale</a>
      <a href="./innovazione.html" class="active" aria-current="page">Innovazione</a>
      <a href="./esploratore.html" style="color:var(--amber);">Esploratore ↗</a>
    </nav>
  </div>
</div>

<main>
<div class="wrap">

  <div class="home-hero">
    <div class="hdr-badge" style="display:inline-block;margin-bottom:14px;">INNOVAZIONE</div>
    <h1 class="page-lead" style="font-size:34px;font-weight:700;">L'aiuto di Stato raggiunge chi innova?</h1>
    <p class="page-deck">
      Incrociando i beneficiari con i loro <strong>brevetti</strong> (famiglie DOCDB di PATSTAT, via codice Orbis BvD):
      solo l'<strong>1,6% delle imprese aiutate</strong> detiene brevetti, ma cattura il <strong>%%PCTESL%% % dell'aiuto</strong>.
      <strong>%%TOP1NM%%</strong> da sola pesa %%TOP1FAM%% famiglie brevettuali.%%GREENDECK%%
    </p>
    <p class="src">%%FAMK%% collegamenti impresa–brevetto verso i beneficiari <abbr title="Registro Nazionale Aiuti">RNA</abbr> · aiuto = <abbr title="Equivalente Sovvenzione Lorda">ESL</abbr> agganciato all'universo Orbis (88,8%)</p>
    <nav class="subnav-links" style="margin-left:0;margin-top:18px;gap:6px;" aria-label="Sezioni">
      <a href="#iv-quanto">① Quanto</a><a href="#iv-chi">② Chi</a><a href="#iv-settori">③ Settori</a><a href="#iv-mappa">④ Dove</a>%%TIMENAV%%%%SOENAV%%%%PATNAV%%
    </nav>
    <div style="background:var(--surface);border:1px solid var(--border);border-left:3px solid var(--steel);border-radius:5px;padding:14px 18px;margin-top:22px;max-width:900px;">
      <div style="font-family:var(--mono);font-size:10px;letter-spacing:.08em;text-transform:uppercase;color:var(--dim);margin-bottom:6px;">Avvertenza · perimetro societario</div>
      <p style="font-size:12px;color:var(--muted);line-height:1.65;">Ogni brevetto è attribuito al <strong>soggetto giuridico che ha ricevuto l'aiuto</strong>, agganciato tramite codice Orbis <abbr title="Bureau van Dijk">BvD</abbr>. All'interno di un gruppo, però, la proprietà intellettuale è spesso depositata da un'altra entità: la capogruppo, una società veicolo dedicata ai brevetti, un'affiliata estera. Un beneficiario può quindi risultare senza brevetti anche quando il suo gruppo innova, e l'entità che detiene i brevetti del gruppo può apparire più innovativa della propria attività effettiva. Lo stesso vale per la geografia: il brevetto segue la sede legale dell'entità, non il luogo in cui si è fatta la ricerca. <strong>I conteggi sono per entità giuridica, non per gruppo</strong>, e vanno letti come un limite inferiore dell'innovazione dei gruppi beneficiari.</p>
    </div>
  </div>

  <!-- ① QUANTO -->
  <section id="iv-quanto">
    <div class="sec-hd"><h2>① Quanto aiuto va a chi innova</h2><span class="sec-note">imprese con almeno un brevetto vs. resto</span></div>
    <div class="kpi-row" style="margin-bottom:22px;">
      <div class="kpi"><div class="kpi-label">Beneficiari che brevettano</div><div class="kpi-val">%%PCTFIRMS%% %</div><div class="kpi-sub">%%NPAT%% su %%NFIRMS%% imprese</div></div>
      <div class="kpi"><div class="kpi-label">Quota di aiuto che ricevono</div><div class="kpi-val">%%PCTESL%% %</div><div class="kpi-sub">€ %%PATESL%% mld su %%TOTESL%% mld</div></div>
      <div class="kpi"><div class="kpi-label">Collegamenti impresa–brevetto</div><div class="kpi-val">%%FAMK%%</div><div class="kpi-sub">%%NFAMDIST%% famiglie distinte</div></div>
      <div class="kpi"><div class="kpi-label">Primo innovatore</div><div class="kpi-val">%%TOP1FAM%%</div><div class="kpi-sub">famiglie · %%TOP1SHORT%%</div></div>
    </div>
    <div class="card">
      <div class="card-title">€ %%TOTESL%% mld di aiuto agganciato · dove va, per tipo di impresa</div>
      <div class="split-bar" style="margin-top:14px;">
        <div style="width:%%PCTESLCSS%%%;background:var(--teal);" title="Imprese che brevettano">brevettano · € %%PATESL%% mld (%%PCTESL%%%)</div>
        <div style="flex:1;background:var(--steel);" title="Altre imprese">altre imprese · € %%RESTESL%% mld</div>
      </div>
    </div>
  </section>

  <!-- ② CHI -->
  <section id="iv-chi">
    <div class="sec-hd"><h2>② Chi innova tra i beneficiari</h2><span class="sec-note">prime 20 imprese per famiglie brevettuali</span></div>
    <div class="card">
      <div class="card-title">Top 20 beneficiari per numero di famiglie brevettuali</div>
      <div class="card-sub">Passa il mouse per aiuto ricevuto, settore e provincia · <span style="color:var(--teal);">le università innovano con aiuti quasi nulli</span></div>
      <div class="chart-h" style="height:560px;"><canvas id="ivFirmChart"></canvas></div>
    </div>
  </section>

  <!-- ③ SETTORI -->
  <section id="iv-settori">
    <div class="sec-hd"><h2>③ Lo scarto settoriale</h2><span class="sec-note">quota sugli aiuti vs quota sui brevetti · ATECO</span></div>
    <div class="card">
      <div class="card-title">Aiuto e innovazione per settore (<abbr title="Classificazione delle Attività Economiche">ATECO</abbr>)</div>
      <div class="card-sub">Per ogni settore, la <span style="color:var(--steel);">●&nbsp;quota sugli aiuti</span> e la <span style="color:var(--teal);">●&nbsp;quota sui brevetti</span>: la distanza tra i due punti è lo <strong>scarto</strong> · scala logaritmica</div>
      <div class="chart-h" style="height:%%SECTH%%px;"><canvas id="ivSectChart"></canvas></div>
      <p class="note" style="margin-top:12px;max-width:900px;">In alto i settori che <span style="color:var(--teal);">innovano più di quanto ricevono</span> — macchinari (%%MACHPS%% dei brevetti, %%MACHAS%% degli aiuti) ed elettronica (%%ELECPS%% vs %%ELECAS%%). In basso quelli che <span style="color:var(--steel);">ricevono più di quanto innovano</span> — commercio, energia, ristorazione, costruzioni: settori di micro-imprese e ditte individuali.</p>
    </div>
  </section>

  <!-- ④ DOVE -->
  <section id="iv-mappa">
    <div class="sec-hd"><h2>④ La geografia dell'innovazione</h2><span class="sec-note">famiglie brevettuali per provincia (NUTS3)</span></div>
    <p class="note" style="margin:0 0 16px;max-width:880px;">La cintura dell'innovazione: <strong>Milano</strong> e <strong>Monza-Brianza</strong> (STMicro), poi <strong>Bologna</strong>, <strong>Torino</strong>, <strong>Brescia</strong> e il cluster veneto (Vicenza, Padova, Treviso). Da confrontare con la <a href="./geografia.html" style="color:var(--teal);">mappa degli aiuti</a>: <strong>Roma</strong> riceve molto aiuto ma brevetta poco.</p>
    <div class="metric-sel" id="iv-metric" role="group" aria-label="Metrica mappa innovazione">
      <span class="metric-lab">Vista</span>
      <button class="n3btn n3-active" data-m="fam" type="button">Famiglie totali</button>
      <button class="n3btn" data-m="perfirm" type="button">Per 1.000 imprese</button>
    </div>
    <div class="map-grid">
      <div class="map-card">
        <div class="map-wrap" style="height:auto;"><svg id="iv-map" style="width:100%;height:auto;display:block;"></svg></div>
        <div class="legend-bins" id="iv-legend"></div>
        <div class="legend-labels" id="iv-legend-lab"></div>
      </div>
      <div class="map-card">
        <div class="card-title">Prime 15 province</div>
        <div class="card-sub" id="iv-list-sub">per famiglie brevettuali</div>
        <div class="map-list" id="iv-list"></div>
      </div>
    </div>
    <div class="map-tooltip" id="iv-tip" role="tooltip" aria-live="polite"></div>
  </section>
%%TIMESECTION%%
%%SOESECTION%%
%%PATSECTIONS%%
</div>
</main>

<footer>
  <div class="wrap"><div class="foot">
    <span><abbr title="Registro Nazionale Aiuti di Stato">RNA</abbr> Aiuti di Stato × PATSTAT · Elaborazione propria</span>
    <div class="foot-links"><a href="index.html">Home</a><a href="geografia.html">Geografia</a><a href="esploratore.html">Esploratore</a></div>
  </div></div>
</footer>

<script>
Chart.defaults.color='#9A938A'; Chart.defaults.font.family="'DM Sans', system-ui, sans-serif"; Chart.defaults.font.size=11;
Chart.defaults.plugins.tooltip.backgroundColor='#FBFAF6'; Chart.defaults.plugins.tooltip.borderColor='#E4E0D7';
Chart.defaults.plugins.tooltip.borderWidth=1; Chart.defaults.plugins.tooltip.padding=10; Chart.defaults.plugins.tooltip.cornerRadius=4;
Chart.defaults.plugins.tooltip.titleColor='#1A1A17'; Chart.defaults.plugins.tooltip.bodyColor='#56524C';
var GRID='rgba(205,199,188,.7)';
var TOP=%%TOPFIRMS%%, SECT=%%SECTORS%%, NUTS=%%NUTS%%, GEOM=%%GEOM%%, BYYEAR=%%TIMEDATA%%, SOE=%%SOE%%, PATD=%%PATDATA%%;
var TEAL='rgba(78,138,107,.82)', STEEL='rgba(127,151,166,.85)', DEEP='rgba(31,86,115,.88)';
var BROWN='#7F5330', BROWNFILL='rgba(127,83,48,.13)';   /* serie fossile — non in news.css */

/* ② top firms */
(function(){
  var lab=TOP.map(function(t){return t.nm;}), val=TOP.map(function(t){return t.fam;});
  new Chart(document.getElementById('ivFirmChart'),{type:'bar',
    data:{labels:lab,datasets:[{data:val,backgroundColor:TOP.map(function(t){return t.esl>=50?'rgba(31,86,115,.85)':'rgba(78,138,107,.82)';}),borderRadius:2,borderSkipped:false}]},
    options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,animation:{duration:700},
      plugins:{legend:{display:false},tooltip:{callbacks:{
        label:function(c){return c.parsed.x.toLocaleString('it-IT')+' famiglie brevettuali';},
        afterLabel:function(c){var t=TOP[c.dataIndex];return 'Aiuto: € '+t.esl.toLocaleString('it-IT')+' mln · ATECO '+t.ateco+' · '+t.prov;}}}},
      scales:{x:{grid:{color:GRID},ticks:{color:'#9A938A'},border:{display:false}},
        y:{grid:{display:false},ticks:{color:'#56524C',font:{size:10}},border:{display:false}}}}});
})();

/* ③ sector dumbbell: aid share vs patent share per ATECO sector */
(function(){
  var S=SECT;  // pre-selected & sorted (highest scarto first) in the builder
  var labels=S.map(function(s){return s.disp;});
  var byLab={}; S.forEach(function(s){byLab[s.disp]=s;});
  var aiuti=S.map(function(s){return {x:Math.max(s.as,0.25),y:s.disp};});
  var brev =S.map(function(s){return {x:Math.max(s.ps,0.25),y:s.disp};});
  var connector={id:'conn',beforeDatasetsDraw:function(ch){
    var ctx=ch.ctx,m0=ch.getDatasetMeta(0).data,m1=ch.getDatasetMeta(1).data; ctx.save(); ctx.lineWidth=2.4;
    for(var i=0;i<m0.length;i++){var a=m0[i],b=m1[i]; if(!a||!b)continue;
      ctx.strokeStyle=(b.x>=a.x)?'rgba(78,138,107,.45)':'rgba(127,151,166,.5)';
      ctx.beginPath(); ctx.moveTo(a.x,a.y); ctx.lineTo(b.x,b.y); ctx.stroke();}
    ctx.restore();}};
  new Chart(document.getElementById('ivSectChart'),{type:'scatter',
    data:{labels:labels,datasets:[
      {label:'Quota sugli aiuti',data:aiuti,backgroundColor:'rgba(127,151,166,.95)',pointRadius:6,pointHoverRadius:8},
      {label:'Quota sui brevetti',data:brev,backgroundColor:'rgba(78,138,107,.95)',pointRadius:6,pointHoverRadius:8}]},
    options:{responsive:true,maintainAspectRatio:false,layout:{padding:{right:10}},
      plugins:{legend:{display:true,position:'top',align:'start',labels:{usePointStyle:true,boxWidth:8,padding:16,color:'#56524C'}},
        tooltip:{callbacks:{title:function(i){var s=byLab[i[0].raw.y];return s.lab+' · '+s.code;},
          label:function(c){return c.dataset.label+': '+c.raw.x.toFixed(1)+'%';},
          afterBody:function(i){var s=byLab[i[0].raw.y];return 'scarto '+((s.ps-s.as)>=0?'+':'')+(s.ps-s.as).toFixed(1)+' pp · € '+s.esl+' mld aiuti';}}}},
      scales:{
        x:{type:'logarithmic',position:'top',min:0.2,suggestedMax:20,title:{display:true,text:'quota sul totale (%) · scala logaritmica',color:'#8C867B'},
           grid:{color:GRID},ticks:{color:'#9A938A',callback:function(v){return [0.5,1,2,5,10,20].indexOf(v)>=0?v+'%':'';}},border:{display:false}},
        y:{type:'category',labels:labels,grid:{display:false},ticks:{color:'#56524C',font:{size:10.5},autoSkip:false},border:{display:false}}}},
    plugins:[connector]});
})();

/* ④ NUTS3 innovation map */
(function(){
  var svg=document.getElementById('iv-map'); if(!svg) return;
  var NS='http://www.w3.org/2000/svg'; svg.setAttribute('viewBox','0 0 '+GEOM.w+' '+GEOM.h);
  var tip=document.getElementById('iv-tip');
  var COLORS=['#E9ECDF','#CBD8B8','#9DBE86','#6E9E5A','#3E7A3E'], NOFILL='#F0ECE3';
  var metric='fam', bins=[], vmin=0, els={};
  function val(c){var d=NUTS[c]; if(!d) return null; if(metric==='fam') return d.fam; return d.nf? d.fam/d.nf*1000 : null;}
  function it(n,dec){return n.toFixed(dec).replace('.',',');}
  Object.keys(GEOM.paths).forEach(function(c){
    var p=document.createElementNS(NS,'path'); p.setAttribute('d',GEOM.paths[c]); p.setAttribute('class','map-region');
    p.addEventListener('mousemove',function(e){showTip(e,c);}); p.addEventListener('mouseleave',function(){tip.style.display='none';});
    svg.appendChild(p); els[c]=p;
  });
  function showTip(e,c){var d=NUTS[c]; tip.style.display='block'; tip.style.left=(e.clientX+14)+'px'; tip.style.top=(e.clientY+14)+'px';
    if(!d){tip.innerHTML='<strong>'+c+'</strong><div class="tt-sub">nessun beneficiario brevettante</div>';return;}
    tip.innerHTML='<strong>'+d.nm+'</strong><div class="tt-esl" style="color:var(--teal);">'+d.fam.toLocaleString('it-IT')+' famiglie</div>'+
      '<div class="tt-sub">'+d.pf.toLocaleString('it-IT')+' imprese brevettano · '+(d.fam/d.nf*1000).toFixed(0)+' ogni 1.000 imprese</div>';}
  function quant(){var vs=Object.keys(GEOM.paths).map(val).filter(function(v){return v!=null;}).sort(function(a,b){return a-b;});
    vmin=vs[0];bins=[];for(var i=1;i<5;i++)bins.push(vs[Math.floor(vs.length*i/5)]);}
  function bi(v){if(v==null)return -1;for(var i=0;i<bins.length;i++){if(v<=bins[i])return i;}return 4;}
  function paint(){quant();
    Object.keys(GEOM.paths).forEach(function(c){var k=bi(val(c));els[c].setAttribute('fill',k<0?NOFILL:COLORS[k]);});
    var lg=document.getElementById('iv-legend');lg.innerHTML='';COLORS.forEach(function(col){var d=document.createElement('div');d.className='legend-bin';d.style.background=col;lg.appendChild(d);});
    var dec=metric==='fam'?0:1;var edges=[vmin].concat(bins).map(function(b){return metric==='fam'?Math.round(b):it(b,dec);});
    document.getElementById('iv-legend-lab').innerHTML=edges.map(function(x){return '<span>'+x+'</span>';}).join('');
    document.getElementById('iv-list-sub').textContent=metric==='fam'?'per famiglie brevettuali':'per famiglie ogni 1.000 imprese';
    var arr=Object.keys(NUTS).map(function(c){return {c:c,v:val(c),d:NUTS[c]};}).filter(function(o){return o.v!=null;}).sort(function(a,b){return b.v-a.v;}).slice(0,15);
    document.getElementById('iv-list').innerHTML=arr.map(function(o,i){var vv=metric==='fam'?o.d.fam.toLocaleString('it-IT'):it(o.v,1);
      return '<div class="map-row"><span class="map-rank">'+(i+1)+'</span><span class="map-name">'+o.d.nm+'</span><span class="map-val" style="color:var(--teal);">'+vv+'</span></div>';}).join('');}
  document.querySelectorAll('#iv-metric .n3btn').forEach(function(b){b.addEventListener('click',function(){
    document.querySelectorAll('#iv-metric .n3btn').forEach(function(x){x.classList.remove('n3-active');});
    b.classList.add('n3-active');metric=b.getAttribute('data-m');paint();});});
  paint();
})();

/* ⑤ time */
if(BYYEAR){(function(){
  var el=document.getElementById('ivTimeChart'); if(!el) return;
  var ys=Object.keys(BYYEAR).map(Number).filter(function(y){return y>=1990&&y<=2024;}).sort(function(a,b){return a-b;});
  new Chart(el,{type:'bar',data:{labels:ys,datasets:[{data:ys.map(function(y){return BYYEAR[y];}),backgroundColor:'rgba(78,138,107,.8)',borderRadius:1}]},
    options:{responsive:true,maintainAspectRatio:false,animation:{duration:600},
      plugins:{legend:{display:false},tooltip:{callbacks:{label:function(c){return c.parsed.y.toLocaleString('it-IT')+' famiglie';}}}},
      scales:{x:{grid:{display:false},ticks:{color:'#56524C',font:{size:9},maxRotation:0,autoSkip:true,maxTicksLimit:12},border:{display:false}},
        y:{grid:{color:GRID},ticks:{color:'#9A938A'},border:{display:false}}}}});
})();}

/* ⑥ imprese di Stato */
if(SOE){
  (function(){
    var E=SOE.entities.filter(function(e){return e.fam>=2;});
    var soeTech={id:'soeTech',afterDatasetsDraw:function(ch){
      var ctx=ch.ctx, meta=ch.getDatasetMeta(0); ctx.save(); ctx.font="10px 'DM Sans',system-ui,sans-serif";
      meta.data.forEach(function(bar,i){ var t=E[i].tech; if(!t) return;
        var x0=ch.scales.x.getPixelForValue(0), w=ctx.measureText(t).width;
        if(bar.x-x0 > w+16){ ctx.fillStyle='rgba(255,255,255,.95)'; ctx.textAlign='right'; ctx.fillText(t, bar.x-7, bar.y+3.5); }
        else { ctx.fillStyle='#4E8A6B'; ctx.textAlign='left'; ctx.fillText(t, bar.x+7, bar.y+3.5); } });
      ctx.restore(); }};
    new Chart(document.getElementById('ivSoeFirmChart'),{type:'bar',
      data:{labels:E.map(function(e){return e.nm;}),datasets:[{data:E.map(function(e){return e.fam;}),
        backgroundColor:E.map(function(e,i){return i===0?'rgba(31,86,115,.88)':'rgba(78,138,107,.82)';}),borderRadius:2,borderSkipped:false}]},
      options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,animation:{duration:700},layout:{padding:{right:96}},
        plugins:{legend:{display:false},tooltip:{callbacks:{
          label:function(c){return c.parsed.x.toLocaleString('it-IT')+' famiglie brevettuali';},
          afterLabel:function(c){var e=E[c.dataIndex],a=[];if(e.tech)a.push('Tecnologia: '+e.tech+' (CPC '+e.cpc+')');a.push('Gruppo: '+e.grp+' · aiuti € '+e.esl.toLocaleString('it-IT')+' mld');return a;}}}},
        scales:{x:{grid:{color:GRID},ticks:{color:'#9A938A'},border:{display:false}},
          y:{grid:{display:false},ticks:{color:'#56524C',font:{size:10.5}},border:{display:false}}}},
      plugins:[soeTech]});
  })();
  if(SOE.by_year){(function(){
    var el=document.getElementById('ivSoeTimeChart'); if(!el) return;
    var ys=Object.keys(SOE.by_year).map(Number).filter(function(y){return y>=1990&&y<=2024;}).sort(function(a,b){return a-b;});
    new Chart(el,{type:'bar',data:{labels:ys,datasets:[{data:ys.map(function(y){return SOE.by_year[y];}),backgroundColor:'rgba(31,86,115,.8)',borderRadius:1}]},
      options:{responsive:true,maintainAspectRatio:false,animation:{duration:600},
        plugins:{legend:{display:false},tooltip:{callbacks:{label:function(c){return c.parsed.y.toLocaleString('it-IT')+' famiglie';}}}},
        scales:{x:{grid:{display:false},ticks:{color:'#56524C',font:{size:9},maxRotation:0,autoSkip:true,maxTicksLimit:12},border:{display:false}},
          y:{grid:{color:GRID},ticks:{color:'#9A938A'},border:{display:false}}}}});
  })();}
}

/* ⑦⑧⑨ metriche PATSTAT: verdi, portata, ricerca pubblica */
if(PATD){
  /* label drawn at the end of a horizontal bar (share of the firm's portfolio) */
  function endLabel(texts){return {id:'endlab'+Math.random(),afterDatasetsDraw:function(ch){
    var ctx=ch.ctx, meta=ch.getDatasetMeta(0), x0=ch.scales.x.getPixelForValue(0);
    ctx.save(); ctx.font="10px 'DM Sans',system-ui,sans-serif";
    meta.data.forEach(function(bar,i){var t=texts[i]; if(!t) return;
      var w=ctx.measureText(t).width;
      if(bar.x-x0 > w+16){ctx.fillStyle='rgba(255,255,255,.95)';ctx.textAlign='right';ctx.fillText(t,bar.x-7,bar.y+3.5);}
      else{ctx.fillStyle='#8C867B';ctx.textAlign='left';ctx.fillText(t,bar.x+7,bar.y+3.5);}});
    ctx.restore();}};}
  function hbar(id,labels,values,colors,plugin,tip){
    return new Chart(document.getElementById(id),{type:'bar',
      data:{labels:labels,datasets:[{data:values,backgroundColor:colors,borderRadius:2,borderSkipped:false}]},
      options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,animation:{duration:650},
        layout:{padding:{right:56}},
        plugins:{legend:{display:false},tooltip:{callbacks:tip}},
        scales:{x:{grid:{color:GRID},ticks:{color:'#9A938A'},border:{display:false}},
          y:{grid:{display:false},ticks:{color:'#56524C',font:{size:10}},border:{display:false}}}},
      plugins:plugin?[plugin]:[]});}

  /* ⑦a quota verde e fossile nel tempo */
  (function(){
    var Y=PATD.year, ys=Y.map(function(r){return r.y;});
    function sh(k){return Y.map(function(r){return r.fam? +(r[k]/r.fam*100).toFixed(2) : null;});}
    new Chart(document.getElementById('ivGreenTimeChart'),{type:'line',
      data:{labels:ys,datasets:[
        {label:'Quota verde',data:sh('gr'),borderColor:'#4E8A6B',backgroundColor:'rgba(78,138,107,.14)',borderWidth:2,pointRadius:0,pointHoverRadius:4,tension:.3,fill:true},
        {label:'Quota fossile',data:sh('dy'),borderColor:BROWN,backgroundColor:BROWNFILL,borderWidth:2,pointRadius:0,pointHoverRadius:4,tension:.3,fill:true}]},
      options:{responsive:true,maintainAspectRatio:false,animation:{duration:650},
        interaction:{mode:'index',intersect:false},
        plugins:{legend:{display:true,position:'top',align:'start',labels:{usePointStyle:true,boxWidth:8,padding:14,color:'#56524C'}},
          tooltip:{callbacks:{label:function(c){var r=Y[c.dataIndex];
            return c.dataset.label+': '+c.parsed.y.toFixed(1)+'% ('+(c.datasetIndex?r.dy:r.gr).toLocaleString('it-IT')+' su '+r.fam.toLocaleString('it-IT')+' famiglie)';}}}},
        scales:{x:{grid:{display:false},ticks:{color:'#56524C',font:{size:9},maxRotation:0,autoSkip:true,maxTicksLimit:12},border:{display:false}},
          y:{grid:{color:GRID},ticks:{color:'#9A938A',callback:function(v){return v+'%';}},border:{display:false}}}}});
  })();

  /* ⑦b imprese per NUMERO di famiglie verdi (volume) */
  (function(){
    var T=PATD.top;
    hbar('ivGreenFirmChart',T.map(function(t){return t.nm;}),T.map(function(t){return t.gr;}),
      T.map(function(){return TEAL;}),
      endLabel(T.map(function(t){return t.gr.toLocaleString('it-IT');})),
      {label:function(c){return c.parsed.x.toLocaleString('it-IT')+' famiglie verdi';},
       afterLabel:function(c){var t=T[c.dataIndex];
         return 'su '+t.fam.toLocaleString('it-IT')+' famiglie ('+(t.gr/t.fam*100).toFixed(1)+'% del portafoglio) · ATECO '+t.ateco+' · '+t.prov;}});
  })();

  /* ⑦b-bis imprese per QUOTA di famiglie verdi (intensità) */
  (function(){
    var T=PATD.gint;
    hbar('ivGreenIntChart',T.map(function(t){return t.nm;}),
      T.map(function(t){return +(t.gr/t.fam*100).toFixed(1);}),
      T.map(function(){return TEAL;}),
      endLabel(T.map(function(t){return t.gr.toLocaleString('it-IT');})),
      {label:function(c){return c.parsed.x.toFixed(1)+'% del portafoglio è verde';},
       afterLabel:function(c){var t=T[c.dataIndex];
         return t.gr.toLocaleString('it-IT')+' famiglie verdi su '+t.fam.toLocaleString('it-IT')+' · ATECO '+t.ateco+' · '+t.prov;}});
  })();

  /* ⑦c settori per quota verde */
  (function(){
    var S=PATD.sec;
    hbar('ivGreenSectChart',S.map(function(s){return s.code+'  '+s.lab;}),S.map(function(s){return s.gs;}),
      S.map(function(){return TEAL;}),
      endLabel(S.map(function(s){return s.gr.toLocaleString('it-IT');})),
      {label:function(c){return c.parsed.x.toFixed(1)+'% di famiglie verdi';},
       afterLabel:function(c){var s=S[c.dataIndex];
         return s.gr.toLocaleString('it-IT')+' verdi su '+s.fam.toLocaleString('it-IT')+' famiglie · € '+s.esl+' mld di aiuti';}});
  })();

  /* ⑧ distribuzione della portata */
  (function(){
    var D=PATD.m.size_dist, ks=['1','2-3','4-9','10+'],
        labs=['1 domanda','2–3 domande','4–9 domande','10+ domande'],
        vals=ks.map(function(k){return D[k]||0;}),
        tot=vals.reduce(function(a,b){return a+b;},0);
    new Chart(document.getElementById('ivScopeChart'),{type:'bar',
      data:{labels:labs,datasets:[{data:vals,backgroundColor:[STEEL,TEAL,TEAL,DEEP],borderRadius:3,borderSkipped:false}]},
      options:{responsive:true,maintainAspectRatio:false,animation:{duration:650},
        plugins:{legend:{display:false},tooltip:{callbacks:{
          label:function(c){return c.parsed.y.toLocaleString('it-IT')+' famiglie ('+(c.parsed.y/tot*100).toFixed(1)+'%)';}}}},
        scales:{x:{grid:{display:false},ticks:{color:'#56524C'},border:{display:false}},
          y:{grid:{color:GRID},ticks:{color:'#9A938A',callback:function(v){return v.toLocaleString('it-IT');}},border:{display:false}}}}});
  })();

  /* ⑨ collaborazione: volume */
  (function(){
    var C=PATD.collab;
    hbar('ivCollabChart',C.map(function(t){return t.nm;}),C.map(function(t){return t.pc;}),
      C.map(function(){return DEEP;}),
      endLabel(C.map(function(t){return t.pc.toLocaleString('it-IT');})),
      {label:function(c){return c.parsed.x.toLocaleString('it-IT')+' famiglie con ricerca pubblica';},
       afterLabel:function(c){var t=C[c.dataIndex];
         return 'su '+t.fam.toLocaleString('it-IT')+' famiglie ('+(t.pc/t.fam*100).toFixed(1)+'% del portafoglio) · ATECO '+t.ateco+' · '+t.prov;}});
  })();

  /* ⑨-bis collaborazione: intensità */
  (function(){
    var C=PATD.cint;
    hbar('ivCollabIntChart',C.map(function(t){return t.nm;}),
      C.map(function(t){return +(t.pc/t.fam*100).toFixed(1);}),
      C.map(function(){return DEEP;}),
      endLabel(C.map(function(t){return t.pc.toLocaleString('it-IT');})),
      {label:function(c){return c.parsed.x.toFixed(1)+'% del portafoglio è co-depositato';},
       afterLabel:function(c){var t=C[c.dataIndex];
         return t.pc.toLocaleString('it-IT')+' famiglie con ricerca pubblica su '+t.fam.toLocaleString('it-IT')+' · ATECO '+t.ateco+' · '+t.prov;}});
  })();
}
</script>
</body>
</html>
'''

rest_esl = round(m["tot_esl_mld"] - m["pat_esl_mld"], 1)

# curate sectors for the dumbbell: material sectors, both extremes of "scarto"
mat = [s for s in data["sectors"] if s["as"] >= 0.8 or s["ps"] >= 0.8]
mat.sort(key=lambda s: -(s["ps"] - s["as"]))            # highest scarto first
sel = (mat[:13] + mat[-11:]) if len(mat) > 24 else mat   # top innovators + most aid-heavy
for s in sel:
    s["disp"] = s["code"] + "  " + s["lab"]
sect_h = len(sel) * 26 + 120

top1 = data["top_firms"][0]
sect_by_code = {s["code"]: s for s in data["sectors"]}

# Orbis names are all-caps; title-casing them is right for prose but mangles the
# brands that are genuinely capitalised. Extend the map when a new firm reaches #1.
BRAND_CASE = {"Stmicroelectronics": "STMicroelectronics", "Ima": "IMA",
              "Sacmi": "SACMI", "Eni": "ENI", "Cnh": "CNH", "Fca": "FCA"}
def pretty(nm):
    out = nm.title()
    for legal in (" S.R.L.", " S.P.A.", " Srl", " Spa", " - S.R.L.", " S.C.A.R.L."):
        out = out.replace(legal, "")
    for k, v in BRAND_CASE.items():
        out = out.replace(k, v)
    return out.strip(" .,-")

top1_nm = pretty(top1["nm"])
green_deck = ""
if pat:
    green_deck = (f" Solo il <strong>{it(pat['green_pct'],1)}% delle famiglie</strong> "
                  f"è cleantech, contro il {it(pat['dirty_pct'],1)}% in tecnologie fossili.")

html = (TPL
  .replace("%%SECTH%%", str(sect_h))
  .replace("%%TIMESECTION%%", TIME_SECTION)
  .replace("%%SOESECTION%%", SOE_SECTION)
  .replace("%%PATSECTIONS%%", PAT_SECTIONS)
  .replace("%%TIMENAV%%", '<a href="#iv-time">⑤ Tempo</a>' if byyear else "")
  .replace("%%SOENAV%%", SOE_NAV)
  .replace("%%PATNAV%%", PAT_NAV)
  .replace("%%SOE%%", SOE_DATA)
  .replace("%%TIMEDATA%%", TIME_DATA)
  .replace("%%PATDATA%%", PAT_DATA)
  .replace("%%GREENDECK%%", green_deck)
  .replace("%%TOP1NM%%", top1_nm)
  .replace("%%TOP1SHORT%%", top1_nm)
  .replace("%%TOP1FAM%%", it(top1["fam"]))
  .replace("%%PCTFIRMS%%", it(m["n_pat_firms"]/m["n_firms"]*100, 1))
  .replace("%%NFAMDIST%%", it(m["pat"]["n_fam"]))
  .replace("%%MACHPS%%", it(sect_by_code["C.28"]["ps"],1)+"%")
  .replace("%%MACHAS%%", it(sect_by_code["C.28"]["as"],1)+"%")
  .replace("%%ELECPS%%", it(sect_by_code["C.26"]["ps"],1)+"%")
  .replace("%%ELECAS%%", it(sect_by_code["C.26"]["as"],1)+"%")
  .replace("%%NPAT%%", f"{m['n_pat_firms']:,}".replace(",", "."))
  .replace("%%NFIRMS%%", it(m["n_firms"]/1e6, 2) + " mln")
  .replace("%%PCTESLCSS%%", str(m["pat_esl_pct"]))
  .replace("%%PCTESL%%", str(m["pat_esl_pct"]).replace(".", ","))
  .replace("%%PATESL%%", str(m["pat_esl_mld"]).replace(".", ","))
  .replace("%%TOTESL%%", str(m["tot_esl_mld"]).replace(".", ","))
  .replace("%%RESTESL%%", str(rest_esl).replace(".", ","))
  .replace("%%FAMK%%", f"{m['fam_links']:,}".replace(",", "."))
  .replace("%%TOPFIRMS%%", json.dumps(data["top_firms"][:20], ensure_ascii=False, separators=(",",":")))
  .replace("%%SECTORS%%", json.dumps(sel, ensure_ascii=False, separators=(",",":")))
  .replace("%%NUTS%%", json.dumps(data["nuts3"], ensure_ascii=False, separators=(",",":")))
  .replace("%%GEOM%%", json.dumps({"w":geo["w"],"h":geo["h"],"paths":geo["paths"]}, separators=(",",":"))))
(ROOT/"site/innovazione.html").write_text(html, encoding="utf-8")
print(f"innovazione.html written ({len(html)//1024} KB)  time-section: {'yes' if byyear else 'no (pending TLS201)'}")
