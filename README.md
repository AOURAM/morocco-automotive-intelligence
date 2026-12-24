# Morocco Automotive & EV Supply Chain Intelligence

**Author:** Maroua El Messari  
**Stage:** Working local data foundation and analytical SQL. Power BI report not yet built.

## Business problem
Automotive businesses and analysts need to understand import concentration, cross-border component exposure, export market shifts and Morocco's EV-related industrial development. This project uses genuine publicly accessible customs statistics and published industrial evidence to identify exposure, not to claim factory-level supply contracts or guaranteed savings.

## Run locally (Windows)
The provided SQLite database and the curated CSVs have already been built and tested. Extract the project ZIP to a short local path, open that folder in VS Code, and use the integrated terminal. Python 3.10+ with SQLite 3.37+ is required; the actual build used Python 3.12 and pandas 2.2.3.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m src.query supply_chain_risk
```

To regenerate the *generated* database and curated files from the included verified data archive (replaces them explicitly):

```powershell
.\.venv\Scripts\python.exe -m src.load --rebuild
```

On macOS/Linux use `.venv/bin/python` instead of the Windows executable. The pipeline makes no web calls. DB and curated CSVs can be used without installing pandas if no rebuild/test is needed. Pandas is used for coverage summaries and audit profiles; exact parsing and SQLite insertion use Decimal and integers.

## What is inside
- `database/automotive.db`: 7 fact tables, 8 dimensions, source-label bridge, audit tables, 9 analytical views.
- `database/schema.sql`, `database/analytical_views.sql`: constraints and reusable SQL.
- `src/extract.py`, `transform.py`, `validate.py`, `load.py`: reproducible load with pinned source hash and raw JSON conversion cross-check.
- `data/raw/`: original private data-foundation archive (23 files).
- `data/gold/`: 16 CSV tables for Power Query (8 dimensions + 7 facts + official report totals); keep fact grains separate.
- `data/processed/`: reconciliations, mapping audit, coverage, analytical view exports, and quality summary.
- `sql/`: business queries, runnable with `python -m src.query trade_analysis`, `supply_chain_risk` or `market_analysis`.
- `powerbi/`: model relationship map and setup/type guide; no PBIX or report is included.
- `tests/`: repeatable tests.
- `docs/data_dictionary.md`: units, grain, lineage and limitations.

## Data sources and coverage
| Source | Coverage and use |
|---|---|
| [Office des Changes trade portal](https://services.oc.gov.ma/DataBase/CommerceExterieur/requete.htm) | HS87 CAF imports by HS10 and partner 2024–2025 |
| [UN Comtrade](https://comtrade.un.org/en/api-docs) | HS8703, 8708, 854430, 850760, 870380, annual imports/exports 2022–2024 |
| [Office des Changes annual report 2025](https://www.oc.gov.ma/fr/publications/rapport-annuel-du-commerce-exterieur-du-maroc-au-titre-de-l-annee-2025) | Published sector exports 2014–2025; selected market breakdowns 2023–2025 |
| [OICA](https://oica.net/production-statistics/) | Total vehicles produced, 2019 and 2021–2025 |
| BTR, COBCO, African Development Bank | Three dated project milestones; links in data |

Every source file has its source metadata in the foundation archive and/or `dim_source`. The original archive hash is pinned in `src/extract.py`. Office values are regime-specific; UN values have different source definitions/units. The report's economic categories are not exact HS codes. In Comtrade, 870380 is part of 8703. Battery and wiring categories are not EV-exclusive; group/residual partners are not individual countries.

## Publication
**The distributed ZIP is PRIVATE working material.** The Git ignore rules deliberately exclude source archive, SQLite file, curated CSVs, analysis outputs, and PBIX files. Do not remove those rules and publish data until publisher rights, required attribution and distribution terms have been reviewed. Code and documentation are independent of the protected materials. No GitHub upload has been performed. If rights allow, publish derived non-reproducing metrics and screenshots with their scope and source labels.
