# Build pipeline (`scripts/`)

```
data/             raw inputs (.csv, data_rna/, nuts_sectors/) and geo/ (region boundaries)
data/generated/   all python-produced data (.json datamarts)
scripts/          the data pipeline, and build_site.py, which writes every page
scripts/sitegen/  page templates (text in Italian and English), chart definitions, names and labels
web/              the chart components (React, Bklit UI), compiled into site/assets/
site/             the published site: Italian pages, en/ English pages, assets/  ← deploys to gh-pages
```

Pages are plain static HTML. Each one carries its own data; charts, fonts and styles are local
files in `site/assets/`. Nothing is fetched at runtime and no CDN is used, so a page also works
when opened straight from disk.

> ⚠️ **Paths.** Scripts hardcode the repo root (`ROOT = .../aiuti_stato`), read inputs from
> `ROOT/data/` and large external files from `~/…/Dropbox/…`, and use `/tmp/*.csv`
> intermediates produced by the shell/`run_*.sh` steps. Adjust before re-running elsewhere.

## Where to change what

| To change | Edit | Then run |
|---|---|---|
| numbers, after a data update | the figures typed by hand (see below); everything else is read from `data/generated/*.json` | `python3 scripts/build_site.py` |
| a text, in either language | `scripts/sitegen/templates/*.html` (`<it>…</it><en>…</en>` side by side) | `python3 scripts/build_site.py` |
| what a chart shows | `scripts/sitegen/pages/*.py` | `python3 scripts/build_site.py` |
| a company name or a category label | `scripts/sitegen/names.py`, `terms.py`, `glossary.py` | `python3 scripts/build_site.py` |
| colours, type, spacing | `site/assets/site.css` (plain CSS) | nothing |
| how a chart is drawn | `web/src/kit/` | `cd web && npm install && npm run build` |
| map boundaries | `data/geo/`, `build_nuts3_geo.py` | `python3 scripts/build_geo_assets.py` |

Do not edit `site/*.html` by hand: the next build overwrites it.

Three safeguards run at every build. If one of them fails nothing is written, so the site never
mixes old and new numbers.

1. The data files are checked against each other: the same total must come out of every file,
   including those written by the Orbis and PATSTAT steps.
2. Sentences that state a fact in words, such as "oltre due terzi", are guarded by `claim(...)`:
   if new data make some false, the build lists them all.
3. **Figures typed by hand.** Some figures are in no datamart: they come from the raw register files
   or from outside sources. They are constants at the top of `sitegen/data.py` (biomethane by year,
   guarantees, GDP, population...) and of `sitegen/pages/geografia.py`, `controllate.py`, `green.py`
   and `innovazione.py`, each with its origin. When the date of the last award changes the build
   stops: redo them, reread the sentences that use them, then update `CHECKED_WITH` in `data.py`.

Each chapter has a pastel colour for its charts, set once in `site/assets/site.css`. Outside the charts
the pages stay navy on white, so colour almost always means data. The one exception is the line on top of
each homepage button, in the colour of the charts of the page it opens.
Two colours have a fixed meaning across the site: light red is crisis aid, green is energy and environment. Category colours and the
order of stacked columns are in `sitegen/terms.py`, with the rule to check before changing them.

## External data inputs

- `data/firms_bvdid.csv` — RNA beneficiaries matched to Orbis BvD IDs (`…ateco…bvdid…nuts2,nuts3,nace`).
- `~/…/Dropbox/orbis_extracted_data/bvdid_patstat_correspondence/bvdid_docdb_family.csv` — BvD ID ↔ DOCDB family (~1.3 GB).
- `~/…/Dropbox/PATSTAT/Autumn 2025/unzipped/tls201_appln_part0{1,2,3}.csv` — applications (~25.6 GB); col 16 `earliest_filing_year`, col 22 `docdb_family_id`, col 1 `appln_id`.
- `~/…/Dropbox/PATSTAT/Autumn 2025/unzipped/tls224_appln_cpc_part0{1,2}.csv` — CPC per application (~11 GB); col 1 `appln_id`, col 2 `cpc_class_symbol`.
- `data/generated/by_nuts3.json`, `data/generated/soe_graph.json` — produced upstream / by the explorer build.

## Run order

### A. Register → Parquet → datamarts (new months start here)
```bash
pip install lxml pyarrow duckdb             # one-off
# delete the last month you have and download it again: it was probably incomplete
# (OpenData_Aiuti_2026_12.xml stops on 2 December). Add the new OpenData_Aiuti_YYYY_MM.xml
# or .zip files to data/data_rna/, then:
python3 scripts/parse_rna.py                # only new files are parsed (all of them: ~2 min)
python3 scripts/build_datamarts.py --firms-csv data/firms_all.csv    # ~45 s
python3 scripts/match_bvdid.py              # firms_all.csv × Orbis → firms_bvdid.csv
python3 scripts/enrich_nuts_nace.py         # by_nuts*, by_nace*, beneficiari_top enrichment
# steps 0 and 2 below (PATSTAT), then step 4:
python3 scripts/build_site.py              # data → all pages, Italian and English
```
The Parquet stage (~1 GB) lives in `~/.cache/aiuti_stato/rna_stage`, or wherever
`RNA_STAGE` points. Run `enrich_nuts_nace.py` after every `build_datamarts.py`: the latter
rewrites `beneficiari_top.json` without the Orbis fields.

The original ETL was never versioned. `build_datamarts.py` was reconstructed from its outputs
and checked with `compare_datamarts.py`: with `--until 2026-03 --legacy-rules` it returns the
files published in July 2026 (same ESL to the cent and same 24,441,855 grants; legal bases,
measures, regional indices and state-owned sections identical; green within 0.01%, digital
within 0.6%). Without `--legacy-rules` it corrects:

| What | Before | Now | Effect on data to March 2026 |
|---|---|---|---|
| Digital tag | keyword `ai` matched the Italian preposition "ai" | real keywords, broadband included | 30.7 → 31.3 bn |
| Green tag, broad | missed "Energia rinnovabile" outside the energy sector, so it excluded grants the strict definition includes | superset of the strict one | 67.8 → 69.0 bn |
| Objectives | `formazione` matched "trasformazione di prodotti agricoli", `sport` matched "esportazione" and "trasporti"; Nuova Sabatini classified differently in two charts | word-safe rules, one mapping for every chart | Labour 16.5 → 10.1 bn, Enterprise 42.0 → 46.5 bn |
| Sector letters | NACE 2 and NACE 2.1 codes kept apart (J.62 and K.62) | Rev. 2 letter derived from the division number | small until 2025, large in 2026 |

### 0. PATSTAT firm metrics → `data/patstat_{firm_metrics.csv,year_metrics.csv,meta.json}`
```bash
pip install duckdb                          # one-off
python3 scripts/build_patstat_metrics.py    # ~20 s, scans ~20 GB of Dropbox derivatives
```
Replaces the old `awk` join on `bvdid_docdb_family.csv` and the `/tmp/fam_counts.csv`
intermediate. Reads the **PATSTAT Global 2026 Spring derivatives** (`Dropbox/PATSTAT_derivatives/
PATSTATGlobal2026Spring_derivatives/`) — the Orbis↔PATSTAT correspondence from layer g, plus
`FamilyInfo_base`, `FamilyInfo_persons` and the IEA / EnergyEnv cleantech classifications.
Outputs one small row per `bvdid`: family and application counts, cleantech / fossil flags,
co-application with public research. The three outputs are git-ignored (licensed source).

Both section ⑤'s `by_year` and section ⑦'s `green_year` now come from
`patstat_year_metrics.csv` (same vintage); `run_tls201.sh` is no longer needed for the site.

### 1. NUTS3 geometry → `data/generated/nuts3_paths.json`
```bash
# first download Eurostat NUTS 2021 03M into data/nuts3_03m.geojson, then:
python3 scripts/build_nuts3_geo.py
```

### 2. Innovation datamart → `data/generated/innovation.json`
```bash
python3 scripts/build_innovation_data.py     # joins patstat_firm_metrics + firms_bvdid (dedup by bvdid)
```
`by_year` (section ⑤) is now derived from `patstat_year_metrics.csv` — the same
2026-Spring vintage as section ⑦'s `green_year` — so the two time charts agree.
The old `/tmp/fam_year.csv` merge step is gone. The `soe` key (state-owned firms) is now built by
this step too, from the same 2026 Spring edition; only its technology labels come from the older step-3 chain (Autumn 2025).

### 3. (superseded) SOE technology labels
Step 2 now builds the section itself, on the same PATSTAT edition. The commands below are only needed to refresh the CPC technology labels.
```bash
# SOE bvdids → families  (after building /tmp/soe_bvdids.txt via build_soe_data.py's step 1)
python3 scripts/build_soe_data.py   # writes /tmp/soe_bvdids.txt, then needs the joins below, then run again
PF=~/…/Dropbox/orbis_extracted_data/bvdid_patstat_correspondence/bvdid_docdb_family.csv
LC_ALL=C awk -F, 'NR==FNR{a[$1]=1;next} ($1 in a){print $1","$2}' /tmp/soe_bvdids.txt "$PF" > /tmp/soe_pairs.csv
cut -d, -f2 /tmp/soe_pairs.csv | sort -u > /tmp/soe_families.txt
bash scripts/run_soe_tls201.sh      # family,year,appln  → /tmp/soe_appln.csv  (~7 min)
cut -d, -f3 /tmp/soe_appln.csv | sort -u > /tmp/soe_applns.txt
bash scripts/run_soe_tls224.sh      # appln,cpc         → /tmp/soe_cpc.csv     (~4 min)
python3 scripts/build_soe_data.py   # final: entities + by_year + top CPC techs
```

### 4. Generate pages (into `site/`)
```bash
python3 scripts/build_site.py               # all pages, Italian and English (~1 s)
python3 scripts/build_site.py panorama      # one page
```
Needs only the Python standard library and the files in `data/generated/`, including `beneficiari_top.json`,
which is not in the repository (it holds a licensed field). Node is needed only to change how charts are drawn:
```bash
cd web && npm install && npm run build      # → site/assets/charts.{js,css}, explorer.{js,css}
```
`web/src/components/charts/` holds the [Bklit UI](https://github.com/bklit/bklit-ui) components as
delivered (MIT licence); the site's own charts are built on them in `web/src/kit/`.

### 5. Deploy (`site/` is the published tree)
```bash
git add -A && git commit -m "…"
git push origin main
git subtree push --prefix site origin gh-pages   # publishes site/ to GitHub Pages
```

## Notes
- CPC `Y` classes (Y02/Y10 tagging scheme) are excluded from the SOE technologies chart.
- Since December 2026 `data/firms_bvdid.csv` also contains ~1.03 M sole proprietorships (16-character
  fiscal codes). An earlier bug in `match_bvdid.py` mangled those codes; it was fixed in July 2026 but
  the match had not been re-run. Coverage went from 88.8% to 92.1% of ESL.
- **Branches.** One tax code can have several Orbis records. Until December 2026 the first one read won, often a
  branch (BvD ID ending in `B`): A2A was in Catanzaro, Enel Produzione in Florence, and 128 bn of aid sat in the
  wrong province. Branch IDs carry no patents either, so ENI, TIM, Saipem and CNR looked like non-innovators. The
  company's own ID (`IT` + tax code) now wins: the share of aid going to patenting firms went from 9.8% to 25.9%.
- State-owned perimeter: the MEF table (`Quadro_Societa_Partecipate_Ministeri.csv`) plus five second-tier
  subsidiaries it does not list: Enel Green Power Italia, Enel X Way Italia, Mercitalia Intermodal, Eni Storage
  Systems and Eni Plenitude Storage Italy (stakes and sources in the `note` field of `soe_graph.json`; the last
  two are jointly held). Enel Produzione is counted together with Enel everywhere (`GROUP` in
  `build_datamarts.py`). It is hand-curated in `soe.json` and `soe_graph.json` and **linked by tax code**: the
  original link by company name had picked 16 namesakes (GSE srl, SACE srl...) and missed 47 listed companies
  (Raffineria di Milazzo, 252 m; RFI, Invitalia...). `build_datamarts.py` only refreshes the amounts.
- Scripts that only produced things no longer on the site (figure generators, the energia focus,
  the old Observable datamarts, the raw RNA downloader) have been removed.
