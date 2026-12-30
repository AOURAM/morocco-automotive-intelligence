# Data publication and attribution review

**Review date:** 30 December 2026  
**Scope:** the free [interactive portfolio dashboard](https://aouram.github.io/automotive/) and the currently published Power BI Studio refresh dataset. This is a documented assessment of the selected use case, not a general data license or legal certification.

## Public material inventory

The repository contains original analytical code, model definitions, a custom visual with an embedded historical analytical snapshot, and 16 curated refresh CSVs. The repository's current tree does not contain the original source ZIP, publisher PDFs, raw API responses, SQLite database, or Power BI cache.

The published fact tables contain:

| Data source | Observations | Public use assessed |
| --- | ---: | --- |
| Office des Changes | 5,888 detailed import rows; 72 report partner rows; 60 sector rows; 12 reconciliation totals | Conditional reuse of public statistical information |
| UN Comtrade | 1,309 bilateral rows and 30 World rows | Limited free analytics and small-data dissemination |
| OICA | 6 national vehicle-production observations | Noncommercial use of statistics |
| Industrial milestones | 3 selected events | Attributed summaries of public facts |

Dimension and metadata tables preserve the source-specific grain, classifications and lineage. Counts refer to the checked-in curated CSV files, verified against the local source-derived snapshot (with Git line-ending normalization). The public HTML contains a smaller analytical snapshot. No raw source archive is required to open the public browser dashboard.

## Provider-specific conditions

### Office des Changes

- Source: [foreign trade statistics portal](https://services.oc.gov.ma/DataBase/CommerceExterieur/presentation.htm) and [official statistical publications](https://www.oc.gov.ma/fr/etudes-et-statistiques/series-statistiques).
- The detailed imports cover 2024–2025. The source catalogue records extraction on 24 December 2026; an independent issue date for every detailed observation is not available in the export. The annual report covers 2025; the source catalogue records its publication on 15 October 2026. The catalogue records the source report URL, table references, units, years and access date.
- Article 6 of [Morocco's Law 31-13 on access to information](https://www.onousc.ma/storage/Loi-31.13-relative-au-droit-d-acces-a-l-information.pdf) permits reuse of publicly released information for legitimate purposes subject to preservation of content, source and issuance-date attribution, and protection of public interests and third-party rights. The Office portal offers statistical queries and CSV extraction.
- This project is an educational portfolio using public numerical observations, without confidential firm-level records. Numeric scaling preserves the underlying amounts; analytical aggregations, growth rates and HHI are identified as calculations. No publisher document is reproduced.
- **Assessment:** conditional public-information reuse. This is not an unconditional open-data license. The absence of a specific issuance date for the detailed extract is documented rather than replaced with an invented date. Obtain clarification from the publisher before offering the full extract as a repackaged data product or changing the intended use.

### UN Comtrade

- Source: [UN Comtrade](https://comtrade.un.org/) for Morocco's selected annual product flows, 2022–2024; retrieved 24 December 2026. Citation: **Source: UN Comtrade**.
- [Re-dissemination policy](https://uncomtrade.org/docs/re-dissemination-of-data/) identifies free visualization and analytics applications and limited data extraction up to 100,000 original records as exempt categories. The general [license agreement](https://comtrade.un.org/en/license-agreement) and [disclaimer](https://uncomtrade.org/docs/read-me-first-disclaimer/) also apply.
- The dashboard is free to access and uses only 1,339 normalized bilateral/World observations, with derived metrics, rankings and charts. It is not a paid redistribution service or large-volume data API.
- **Assessment:** limited free analytics reuse. Reassess any paid service, significantly larger dataset or change in distribution model.

### OICA

- Source: [OICA production statistics](https://oica.net/production-statistics/); Morocco, 2019 and 2021–2025; retrieved 24 December 2026.
- The [FAQ](https://oica.net/faq/) states that statistics are available for noncommercial use without charge. The [legal notice](https://oica.net/legal-notice/) retains rights in website content and documents.
- This project displays six national production observations for free educational/portfolio use. It does not reproduce the OICA PDF or its website.
- **Assessment:** noncommercial statistics use; contact OICA for commercial use or broader republication.

### Industrial milestones

The project reports factual summaries of three published events, not the source articles, artwork or complete press releases:

- [BTR announcement](https://www.btrchina.com/en/news/info.aspx?itemid=1228), 2024.
- [COBCO first manufacturing unit](https://cobco.ma/cobco-inaugurates-its-first-manufacturing-unit-with-a-capacity-of-40000-tons/), 25 June 2025.
- [African Development Bank Gotion announcement](https://www.afdb.org/en/news-and-events/african-development-bank-approves-eu100-million-gotion-power-morocco-develop-africas-first-lithium-ion-phosphate-battery-gigafactory-95727), 24 July 2026.

These are attributed historical event summaries. Reported plans, announced capacity and financing milestones are not actual output or verified future production.

## Publication controls

The `publication_status` field in the public `Refresh_data/dim_source.csv` reflects this review for the selected statistical observations or summaries. It does not authorize publication of the original documents named in the source catalogue. Values:

- `conditional_public_information_reuse`: public Moroccan statistics with the conditions and limitations above.
- `limited_free_analytics_reuse`: limited UN Comtrade observations within the assessed free visualization/analytics scope.
- `noncommercial_statistics_use`: OICA selected published statistics for the free portfolio.
- `public_event_fact_summary`: selected attributed event facts.

The original source archive retains its original provenance flags. Rebuilds can regenerate the old flags; this checklist remains the publication assessment. Review new data, altered scope, and publisher conditions before republishing.

Keep source archives, raw provider documents, credentials, personal configuration and cached data out of the public repository. Third-party terms apply independently of the code. Neither this review nor public availability grants a blanket license over the underlying materials. The public dashboard identifies sources and scenario assumptions; the proposed country plan is hypothetical and does not prove procurement feasibility or savings.
