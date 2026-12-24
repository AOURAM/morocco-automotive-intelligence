-- Q1. China sourcing exposure for HS8708, Office CAF scope (not all imports).
SELECT year,hs4_code,partner_name,
 ROUND(trade_value_mad_milli/1000.0,3) AS import_value_mad,
 ROUND(100*share,2) AS import_share_pct,partner_rank
FROM v_caf_hs4_exposure WHERE hs4_code='8708' AND partner_key='UN:156' ORDER BY year;

-- Q2. Within-source concentration. Residual buckets create bounds rather than an exact HHI.
SELECT year,hs4_code,ROUND(identified_area_hhi_lower,2) AS hhi_lower,
 ROUND(bucket_hhi_upper,2) AS hhi_upper,ROUND(100*top3_bucket_share,2) AS top3_bucket_share_pct,
 ROUND(100*unresolved_share,4) AS unresolved_pct
FROM v_caf_concentration WHERE hs4_code='8708' ORDER BY year;

-- Q3. Lithium-ion accumulators (all uses) imports from China; not EV-only.
SELECT year, product_key, partner_name, ROUND(trade_value_usd_milli/1000.0,3) AS value_usd,
 ROUND(100*world_share,2) AS world_share_pct
FROM v_comtrade_exposure WHERE product_key='H6:850760' AND flow_key='M' AND partner_key='UN:156'
ORDER BY year;

-- Q4. Hypothetical reallocation of 20% of 2025 China-origin HS8708 CAF imports.
-- This is a volume/value exposure scenario, NOT saved cost or feasible capacity.
SELECT year, ROUND(trade_value_mad_milli/1000.0,2) AS baseline_value_mad,
 0.20 AS reallocation_fraction, ROUND(trade_value_mad_milli/1000.0*0.20,2) AS hypothetical_reallocated_value_mad
FROM v_caf_hs4_exposure WHERE year=2025 AND hs4_code='8708' AND partner_key='UN:156';
