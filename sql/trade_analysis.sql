-- Q1. Compare industry performance on annual published source series; no currency conversion.
SELECT year, automotive_exports_million_mad, vehicles_produced,
       ROUND(100.0 * automotive_exports_million_mad / NULLIF(national_exports_million_mad,0),2) AS auto_export_share_pct
FROM v_industry_overview WHERE year BETWEEN 2022 AND 2025 ORDER BY year;

-- Q2. World imports and exports per selected HS item; one series per row.
SELECT year,product_key,flow_key,ROUND(trade_value_usd_milli/1000.0,3) AS trade_value_usd
FROM fact_comtrade_world WHERE product_key='H6:8708' ORDER BY year,flow_key;
