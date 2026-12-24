-- Product/year and direction remain in the grain. Never sum overlapping H6 levels.
CREATE VIEW v_comtrade_world_reconciliation AS
WITH b AS (
 SELECT year,product_key,flow_key,SUM(trade_value_usd_milli) AS bilateral_sum_usd_milli,COUNT(*) AS partner_rows
 FROM fact_comtrade_bilateral GROUP BY year,product_key,flow_key
)
SELECT w.year,w.product_key,w.flow_key,w.trade_value_usd_milli AS world_usd_milli,
 b.bilateral_sum_usd_milli,b.bilateral_sum_usd_milli-w.trade_value_usd_milli AS difference_usd_milli,b.partner_rows
FROM fact_comtrade_world w JOIN b USING(year,product_key,flow_key);

CREATE VIEW v_report_partition_reconciliation AS
SELECT a.year,a.flow_key,a.report_group_key,a.published_total_million_mad,
 SUM(f.trade_value_million_mad) AS partition_sum_million_mad,
 SUM(f.trade_value_million_mad)-a.published_total_million_mad AS difference_million_mad
FROM audit_report_partition_total a JOIN fact_report_partner_trade f USING(year,flow_key,report_group_key)
GROUP BY a.year,a.flow_key,a.report_group_key,a.published_total_million_mad;

CREATE VIEW v_caf_hs4_partner AS
SELECT f.year,p.hs4_code,f.partner_key,d.partner_name,d.partner_type,
 SUM(f.trade_value_mad_milli) AS trade_value_mad_milli,
 SUM(f.net_weight_kg_milli) AS net_weight_kg_milli,
 COUNT(*) AS detail_rows
FROM fact_morocco_caf_import f JOIN dim_hs_product p USING(product_key)
JOIN dim_partner d USING(partner_key)
GROUP BY f.year,p.hs4_code,f.partner_key,d.partner_name,d.partner_type;

CREATE VIEW v_caf_hs4_exposure AS
SELECT *, trade_value_mad_milli*1.0/NULLIF(SUM(trade_value_mad_milli) OVER(PARTITION BY year,hs4_code),0) AS share,
 DENSE_RANK() OVER(PARTITION BY year,hs4_code ORDER BY trade_value_mad_milli DESC) AS partner_rank,
 ROW_NUMBER() OVER(PARTITION BY year,hs4_code ORDER BY trade_value_mad_milli DESC,partner_key) AS bucket_position
FROM v_caf_hs4_partner;

CREATE VIEW v_comtrade_exposure AS
SELECT b.year,b.product_key,b.flow_key,b.partner_key,p.partner_name,p.partner_type,
 b.trade_value_usd_milli,w.trade_value_usd_milli AS world_value_usd_milli,
 1.0*b.trade_value_usd_milli/NULLIF(w.trade_value_usd_milli,0) AS world_share,
 DENSE_RANK() OVER(PARTITION BY b.year,b.product_key,b.flow_key ORDER BY b.trade_value_usd_milli DESC) AS partner_rank,
 ROW_NUMBER() OVER(PARTITION BY b.year,b.product_key,b.flow_key ORDER BY b.trade_value_usd_milli DESC,b.partner_key) AS bucket_position
FROM fact_comtrade_bilateral b JOIN fact_comtrade_world w USING(year,product_key,flow_key)
JOIN dim_partner p USING(partner_key);

-- Residual buckets included only as buckets: their squared shares describe an upper bound
-- for unknown partners' contribution, not the exact individual-country HHI.
CREATE VIEW v_caf_concentration AS
SELECT year,hs4_code,COUNT(*) AS partner_buckets,
 SUM(share*share)*10000 AS bucket_hhi_upper,
 SUM(CASE WHEN partner_type='area' THEN share*share ELSE 0 END)*10000 AS identified_area_hhi_lower,
 SUM(CASE WHEN partner_type<>'area' THEN share ELSE 0 END) AS unresolved_share,
 SUM(CASE WHEN bucket_position<=3 THEN share ELSE 0 END) AS top3_bucket_share
FROM v_caf_hs4_exposure GROUP BY year,hs4_code;

CREATE VIEW v_comtrade_concentration AS
SELECT year,product_key,flow_key,COUNT(*) AS partner_buckets,
 SUM(world_share*world_share)*10000 AS bucket_hhi_upper,
 SUM(CASE WHEN partner_type='area' THEN world_share*world_share ELSE 0 END)*10000 AS identified_area_hhi_lower,
 SUM(CASE WHEN partner_type<>'area' THEN world_share ELSE 0 END) AS unresolved_share,
 SUM(CASE WHEN bucket_position<=3 THEN world_share ELSE 0 END) AS top3_bucket_share
FROM v_comtrade_exposure GROUP BY year,product_key,flow_key;

CREATE VIEW v_industry_overview AS
SELECT y.year,
  MAX(CASE WHEN e.sector_key='automotive_sector' THEN e.export_value_million_mad END) AS automotive_exports_million_mad,
  MAX(CASE WHEN e.sector_key='all_exports' THEN e.export_value_million_mad END) AS national_exports_million_mad,
  MAX(CASE WHEN e.sector_key='construction' THEN e.export_value_million_mad END) AS construction_exports_million_mad,
  MAX(CASE WHEN e.sector_key='wiring' THEN e.export_value_million_mad END) AS wiring_exports_million_mad,
  MAX(CASE WHEN e.sector_key='powertrain' THEN e.export_value_million_mad END) AS powertrain_exports_million_mad,
  MAX(p.vehicles_produced) AS vehicles_produced
FROM dim_year y LEFT JOIN fact_sector_export e USING(year)
LEFT JOIN fact_vehicle_production p USING(year)
GROUP BY y.year;

CREATE VIEW v_report_market_exposure AS
SELECT f.year,f.report_group_key,f.flow_key,f.partner_key,p.partner_name,f.partner_is_residual,
 f.trade_value_million_mad,a.published_total_million_mad,
 1.0*f.trade_value_million_mad/NULLIF(a.published_total_million_mad,0) AS published_total_share
FROM fact_report_partner_trade f JOIN audit_report_partition_total a USING(year,flow_key,report_group_key)
JOIN dim_partner p USING(partner_key);
