-- Q1. Passenger-car export markets from UN Comtrade; country rows only, World excluded.
SELECT year,partner_name,ROUND(trade_value_usd_milli/1000.0,2) AS exports_usd,
 ROUND(100*world_share,2) AS world_share_pct,partner_rank
FROM v_comtrade_exposure WHERE product_key='H6:8703' AND flow_key='X'
AND partner_type='area' AND partner_rank<=5 ORDER BY year,partner_rank;

-- Q2. 2025 reported top destinations + residual; official report scope is not HS8703.
SELECT year,partner_name,trade_value_million_mad,ROUND(100*published_total_share,2) AS published_total_share_pct,
 partner_is_residual
FROM v_report_market_exposure WHERE year=2025 AND report_group_key='passenger_cars' AND flow_key='X'
ORDER BY trade_value_million_mad DESC;

-- Q3. Date and status, not measured output, not an exhaustive census.
SELECT p.project_name,p.location,p.investor,f.event_date,f.event_status,
 f.capacity_value,f.capacity_unit,f.capacity_status,f.note
FROM fact_industrial_milestone f JOIN dim_project p USING(project_key) ORDER BY f.event_date;
