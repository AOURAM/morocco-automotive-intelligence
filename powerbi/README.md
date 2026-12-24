# Power BI Desktop: connection-ready handoff

The database is built. This folder is a setup specification, not an installed or tested Power BI report. We will design and test the dashboard in Power BI Desktop in the next phase.

1. Extract the project on your Windows PC and open Power BI Desktop.
2. Use Get Data > Text/CSV on the files in `data/gold` one at a time. Keep the names matching the CSV filename. Alternatively create a Power Query function to read the local gold folder; the CSVs are UTF-8 with a BOM.
3. Apply data types **before** loading: all keys (other than year and UN numeric partner code) and HS codes must be Text; year, milli-valued fields, counts, flags, capacity and published million-MAD fields Whole Number; event_date Date. Never convert HS codes into numeric types. Treat empty fields as null.
4. In Model view create the specified one-to-many, single-direction relationships from `relationships.csv`. Disable guessed relationships that are not listed. Do not relate facts directly. Hide raw source_row, scaled numeric fields and technical keys from the report view after measures are created.
5. Use explicit DAX measures; scaled values are SUM(integer)/1000, published report values are SUM(million-MAD) only within selected group/series. Gold is already normalized; Power Query handles types, source path and final loading, not duplicate cleaning.
6. Use slicers from the dimensions (year, HS group, partner) only on applicable visual groups. World fact has no partner relationship; denominator remains World when a partner is filtered. The separate report totals table holds published denominator, not constituent rows. Avoid sourcing filters on industry overview or project visuals that do not have those dimensions.
7. In the next phase, create DAX measures with guardrails against mixed HS levels and sector totals; add business narrative, tooltips, scenario parameters and test results. No artificial months, no missing-year zeros, no inferred savings.
