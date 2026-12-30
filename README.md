# Morocco Automotive & EV Supply Chain Intelligence

**[Open the interactive dashboard ↗](https://aouram.github.io/automotive/)** · Explore all five pages in your browser. No installation or sign-in required.

Data Analytics · Business Intelligence · Data Engineering

An end-to-end analytics project that explores Morocco's automotive export performance, import dependencies, EV-related trade and sourcing alternatives using historical customs statistics and published industry evidence.

## Business questions

- How has Morocco's automotive industry evolved, and which subsectors contribute most to exports?
- Which countries supply vehicle parts, and where is import exposure concentrated?
- How does China exposure differ across EV-related product categories?
- Which export markets are most important, and how have their shares changed?
- How could a hypothetical redistribution of vehicle-parts imports affect country concentration and required growth?

## Interactive dashboard

The five-page Power BI Studio combines historical analysis, clickable charts, year and product selectors, and a scenario-based sourcing decision engine.

| Page | Purpose |
| --- | --- |
| Executive | Automotive exports, national export share, vehicle production and subsector mix |
| Sourcing | Import origins, country concentration and selected-year comparisons |
| EV & China | China exposure across selected products, trade trajectories and industrial milestones |
| Export markets | Leading destinations, market shares and historical comparisons |
| Simulator | Proposed import flows, target coverage, concentration impact, alternative objectives and downloadable country plans |

### Decision support example

The simulator uses observed HS 8708 vehicle-parts import values, with a hypothetical maximum growth limit per alternative origin. It compares minimizing overall country concentration (HHI) with minimizing the largest required percentage growth.

For the 2025 baseline, assuming a 10% growth limit for each of the five modeled alternatives:

| Target shift from China | HHI change under lowest concentration |
| --- | ---: |
| 15% | −1.1 points |
| 20% | +4.4 points |

The 15% scenario illustrates a way to reduce both China exposure and modeled concentration within the selected assumptions. The maximum-shift control searches five-percentage-point increments. This is a conditional trade-value scenario; actual supplier capacity, costs, quality, lead times and contractual feasibility require separate validation.

## Architecture

```mermaid
flowchart LR
    A["Customs statistics and industry records"] --> B["Python ETL and validation"]
    B --> C["SQLite analytical model"]
    C --> D["SQL views and curated CSVs"]
    D --> E["Power BI semantic model"]
    E --> F["Interactive dashboard and simulator"]
```

| Layer | Technology and implementation |
| --- | --- |
| Ingestion | Python, CSV and JSON, SHA-256 source verification |
| Transformation | pandas, exact decimal parsing, source-specific keys and validated fact grains |
| Storage | SQLite, 7 fact tables, 8 dimensions, constraints and audit tables |
| Analysis | SQL analytical views, DAX and concentration measures |
| Presentation | Power BI project (PBIP), Power Query and an interactive JavaScript custom visual |
| Quality | Python unit tests, source reconciliation and independent scenario calculations |

## Explore the Power BI project

1. Clone or download the repository.
2. Open [Morocco_Automotive_Studio.pbip](powerbi/Morocco_Automotive_Studio/Morocco_Automotive_Studio.pbip) in Power BI Desktop on Windows. Keep the Report and SemanticModel folders alongside the launcher.
3. Use the green navigation bar to move between the five sections. Select a year or product to explore the data.
4. In Simulator, adjust the target shift, growth limit and optimization objective. The decision panel explains the resulting trade-off.

The interface uses a private, uncertified custom visual included in the project. Power BI Desktop must permit local custom visuals. The visual can export the proposed country plan as CSV where that permission is available. The JavaScript implementation is in [Components/visual.js](powerbi/Morocco_Automotive_Studio/Components/visual.js).

For a fresh clone, open **Home → Transform data → Edit parameters** in Power BI Desktop and set `DataFolder` to the full path of your authorized `Refresh_data` folder inside the Studio directory (or your generated `data/gold` folder). The default is `C:\AutoStudio\Refresh_data`. Select OK and refresh; all 16 CSV queries use this one parameter. An embedded historical snapshot supports offline visualization if the model feed is incomplete.

See [the dashboard setup notes](powerbi/Morocco_Automotive_Studio/START_HERE.txt) for details. **[Launch the live interactive dashboard](https://aouram.github.io/automotive/)** · Hosted on GitHub Pages and available without Power BI. The hosted edition includes source attribution and a historical analytical snapshot.

## Repository structure

```text
morocco-automotive-intelligence/
├── src/          # Extraction, transformation, validation and loading
├── database/     # Schema and analytical views
├── sql/          # Trade, sourcing and market analysis
├── tests/        # Reproducible pipeline tests
├── docs/         # Data dictionary and methodology
├── powerbi/
│   ├── relationships.csv
│   └── Morocco_Automotive_Studio/
│       ├── Morocco_Automotive_Studio.pbip
│       ├── Morocco_Automotive_Studio.Report/
│       ├── Morocco_Automotive_Studio.SemanticModel/
│       └── Components/
├── requirements.txt
└── README.md
```

The original archive, generated SQLite database and pipeline output directories are local working materials and are excluded by the root Git ignore rules.

## Run the data pipeline locally

Python 3.10+ and SQLite 3.37+ are required. The original build used Python 3.12 and pandas 2.2.3.

The original, validated source archive is required to rebuild the database. Obtain an authorized copy of the expected foundation archive before running the following commands; a fresh public clone alone is insufficient for the full pipeline.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.load --archive "path/to/Morocco_Automotive_Data_Foundation_v0.2.zip"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m src.query supply_chain_risk
```

Use `--rebuild` only when intentionally replacing existing generated outputs. On macOS or Linux use `.venv/bin/python` instead of the Windows executable. Other SQL analysis options are `trade_analysis` and `market_analysis`.

## Data sources and coverage

| Source | Coverage and use |
| --- | --- |
| [Office des Changes trade portal](https://services.oc.gov.ma/DataBase/CommerceExterieur/requete.htm) | Customs imports, HS87 by HS10 and partner, 2024–2025 |
| [Office des Changes annual foreign trade report](https://www.oc.gov.ma/fr/publications/rapport-annuel-du-commerce-exterieur-du-maroc-au-titre-de-l-annee-2025) | Sector exports, 2014–2025; selected partner series, 2023–2025 |
| [UN Comtrade](https://comtrade.un.org/en/api-docs) | Selected automotive and EV-related HS products, 2022–2024 |
| [OICA production statistics](https://oica.net/production-statistics/) | Vehicle production, 2019 and 2021–2025 |
| BTR, COBCO and African Development Bank | Published industrial project milestones |

## Validation and limitations

- The pipeline verifies source archive hashes, fact grains, keys and data types, and reconciles source totals.
- The interactive dashboard implementation was tested with 460 dashboard selections and 336 simulator scenarios in a Chromium-based simulated Power BI host. The scenario arithmetic was independently checked against the source import values.
- Final rendering and refresh in Power BI Desktop remain subject to local verification.
- Missing observations are preserved. Monetary units and source definitions are kept separate.
- HS 870380 is a subset of HS 8703. Batteries and wiring may have non-EV uses. Residual partner groups are not necessarily single countries.
- The simulator uses assumed growth limits and historical trade values. It does not establish spare capacity, quote prices or predict savings.

See the [data dictionary](docs/data_dictionary.md) for source scope, units, methodology and quality checks.

## Data reuse

The free educational and portfolio use of the selected statistical observations has been reviewed against the source providers’ published conditions. See the [data publication and attribution review](docs/data_publication_review.md) for the public-file inventory, coverage, permitted scope and remaining limitations. Third-party data retains its applicable source terms; this repository does not grant a blanket redistribution license. The source archive and publisher PDFs are excluded. The detailed Office des Changes extract has conditional reuse and attribution requirements; obtain publisher clarification before repackaging it as a data product.

**Author:** [Maroua El Messari](https://www.linkedin.com/in/maroua-el-messari-5866ab384/) · [GitHub](https://github.com/AOURAM)
