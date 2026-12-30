# Data model, grain and safeguards

All annual facts refer to calendar year; no fake monthly rows. Actual observation counts: 7,368 (different units and domains; do not treat as a business metric). Source row is one-based data-record ordinal after the header (or raw API JSON array), not a database row ID.

| Table | Unique grain | Numeric columns and units |
|---|---|---|
| fact_morocco_caf_import | year × national HS10 × partner × CAF flow | trade_value_mad_milli = 1/1000 MAD, net_weight_kg_milli = 1/1000 kg |
| fact_comtrade_bilateral | year × H6 item × trade partner × flow | trade_value_usd_milli = 1/1000 USD; net_weight_kg_milli, quantity_milli = 1/1000 source unit |
| fact_comtrade_world | year × H6 item × flow | same as bilateral; World total not part of bilateral facts |
| fact_report_partner_trade | year × report group × partner × flow | trade_value_million_mad = million MAD, report rounding; includes named and residual partner buckets |
| fact_sector_export | year × sector series | export_value_million_mad = million MAD |
| fact_vehicle_production | year × country × scope | vehicles_produced = vehicle units |
| fact_industrial_milestone | project × dated published event × status | capacity_value + capacity_unit, nonadditive |

Precision: source records have up to three decimal places. Money, kilograms and source quantity parsed as Decimal and stored in SQLite as integer thousandths; divide by 1,000 only at the measurement/presentation layer. Published million MAD values remain integer millions, not scaled thousandths. Some Comtrade quantity values are estimates or have an unspecified unit (-1); retain source flags and do not aggregate different unit codes. For unit values exclude zero/missing weight and treat value per kg only as a statistical proxy, not a price or procurement cost.

## Dimensions
- `dim_year.year` is the annual relationship key.
- `dim_partner.partner_key`: UN numeric reference key (e.g. UN:156 for China) or source-specific key. Official mappings use the active UN area where verified. Report and Office residuals remain distinct from each other and UN residuals. Monaco is intentionally source-specific; UN reference returned a non-equivalent area for the apparent ISO code. Unused reference codes remain in the original file. `partner_type` distinguishes area, residual, world, group and unmapped. No forced join on ISO or translated name.
- `map_partner_source`: audited source-label concordance, not a relationship in Power BI.
- `dim_hs_product.product_key`: classification-specific string. ODC_HS10 and UN H6 remain separate; hs4_code supports source-specific grouping, not a cross-source equivalence. H6:870380 is a child of H6:8703. Measure guard: one explicit H6 product key selected.
- `dim_flow.flow_key`: M/X for UN and report, M_CAF for Office detailed imports; no harmonization across sources without methodology reconciliation.
- `dim_source.source_key`: publishers, files, URLs, coverage, scope, units, notes and source publication status. Project events have exact source URL and separate capacity source URL.
- `dim_report_product_group`, `dim_sector_series`, `dim_project`: separate definitions; sector totals and subsectors cannot be added together, capacity cannot be summed across different units or phases.

## Audit
- All source archive members checked against SHA256 manifest; source zip itself pinned.
- Raw Comtrade JSON compared by key, value, net weight, quantity and flags to the source pack's CSV conversion. All six raw responses preserved.
- SQLite strict types, nonnegative checks, foreign keys and unique fact grains. 30 Comtrade World groups reconcile to within USD 0.10 (actual max USD 0.004); 12 report totals reconcile within MAD 1 million rounding.
- HHI bounds: identified-area shares squared form a lower bound (exclude residual/unmapped); treat residual buckets as one area to get a conservative upper bound. Top-three bucket share uses exactly the top three buckets by value (deterministic ties); it is not necessarily top-three named countries when residual groups are present.
- 2025 detailed international observations unavailable; 2020 OICA absent. Office query for monthly 2022–2025 returned results but export failed, so no monthly data. Missing years must remain blank.
- Do not use trade origin as evidence of company ownership, procurement contracts or domestic availability. Sourcing simulator may show hypothetical value reallocation, not cost savings, feasibility or actual supplier capacity.


The published refresh snapshot uses the provider-specific review statuses documented in [Data publication and attribution review](data_publication_review.md). The source archive's original status flags are retained as provenance.
