PRAGMA foreign_keys = ON;

CREATE TABLE dim_year (
  year INTEGER PRIMARY KEY CHECK(year BETWEEN 1900 AND 2100)
) STRICT;
CREATE TABLE dim_source (
  source_key TEXT PRIMARY KEY NOT NULL,
  publisher TEXT NOT NULL, file_path TEXT NOT NULL,
  url TEXT NOT NULL, coverage TEXT NOT NULL,
  grain TEXT NOT NULL, units TEXT NOT NULL, notes TEXT NOT NULL,
  access_date TEXT NOT NULL,
  publication_status TEXT NOT NULL DEFAULT 'private_pending_review'
) STRICT;
CREATE TABLE dim_partner (
  partner_key TEXT PRIMARY KEY NOT NULL,
  partner_name TEXT NOT NULL, un_partner_code INTEGER UNIQUE,
  iso3 TEXT, partner_type TEXT NOT NULL
    CHECK(partner_type IN ('area','residual','group','world','unmapped')),
  CHECK(iso3 IS NULL OR length(iso3)=3)
) STRICT;
CREATE TABLE map_partner_source (
  source_system TEXT NOT NULL, source_partner_label TEXT NOT NULL,
  partner_key TEXT NOT NULL REFERENCES dim_partner(partner_key),
  match_status TEXT NOT NULL CHECK(match_status IN ('official_code','reviewed_label','source_residual','unmapped')),
  PRIMARY KEY(source_system, source_partner_label)
) STRICT;
CREATE TABLE dim_hs_product (
  product_key TEXT PRIMARY KEY NOT NULL,
  classification TEXT NOT NULL, hs_code TEXT NOT NULL,
  hs_level INTEGER NOT NULL CHECK(hs_level IN (4,6,10)),
  product_name TEXT NOT NULL, hs4_code TEXT NOT NULL,
  scope_note TEXT NOT NULL,
  parent_product_key TEXT REFERENCES dim_hs_product(product_key),
  UNIQUE(classification,hs_code),
  CHECK(length(hs_code)=hs_level AND hs_code NOT GLOB '*[^0-9]*')
) STRICT;
CREATE TABLE dim_flow (
  flow_key TEXT PRIMARY KEY NOT NULL,
  flow_name TEXT NOT NULL
) STRICT;
CREATE TABLE dim_report_product_group (
  report_group_key TEXT PRIMARY KEY NOT NULL, group_name TEXT NOT NULL, scope_note TEXT NOT NULL
) STRICT;
CREATE TABLE dim_sector_series (
  sector_key TEXT PRIMARY KEY NOT NULL, sector_name TEXT NOT NULL,
  series_role TEXT NOT NULL CHECK(series_role IN ('national_total','sector_total','subsector'))
) STRICT;
CREATE TABLE dim_project (
  project_key TEXT PRIMARY KEY NOT NULL, project_name TEXT NOT NULL,
  location TEXT NOT NULL, investor TEXT NOT NULL, technology TEXT NOT NULL
) STRICT;

CREATE TABLE fact_morocco_caf_import (
  year INTEGER NOT NULL REFERENCES dim_year(year),
  product_key TEXT NOT NULL REFERENCES dim_hs_product(product_key),
  partner_key TEXT NOT NULL REFERENCES dim_partner(partner_key),
  flow_key TEXT NOT NULL REFERENCES dim_flow(flow_key) CHECK(flow_key='M_CAF'),
  source_key TEXT NOT NULL REFERENCES dim_source(source_key),
  source_row INTEGER NOT NULL CHECK(source_row>0),
  source_partner_label TEXT NOT NULL,
  source_product_label TEXT NOT NULL,
  trade_value_mad_milli INTEGER NOT NULL CHECK(trade_value_mad_milli>=0),
  net_weight_kg_milli INTEGER NOT NULL CHECK(net_weight_kg_milli>=0),
  PRIMARY KEY(year,product_key,partner_key,flow_key),
  UNIQUE(source_key,source_row)
) STRICT;
CREATE TABLE fact_comtrade_bilateral (
  year INTEGER NOT NULL REFERENCES dim_year(year),
  product_key TEXT NOT NULL REFERENCES dim_hs_product(product_key),
  partner_key TEXT NOT NULL REFERENCES dim_partner(partner_key) CHECK(partner_key<>'UN:0'),
  flow_key TEXT NOT NULL REFERENCES dim_flow(flow_key) CHECK(flow_key IN ('M','X')),
  source_key TEXT NOT NULL REFERENCES dim_source(source_key),
  source_row INTEGER NOT NULL CHECK(source_row>0),
  trade_value_usd_milli INTEGER NOT NULL CHECK(trade_value_usd_milli>=0),
  net_weight_kg_milli INTEGER CHECK(net_weight_kg_milli>=0),
  net_weight_estimated INTEGER NOT NULL CHECK(net_weight_estimated IN (0,1)),
  quantity_milli INTEGER CHECK(quantity_milli>=0),
  quantity_unit_code INTEGER NOT NULL,
  quantity_estimated INTEGER NOT NULL CHECK(quantity_estimated IN (0,1)),
  is_reported INTEGER NOT NULL CHECK(is_reported IN (0,1)),
  is_aggregate INTEGER NOT NULL CHECK(is_aggregate IN (0,1)),
  PRIMARY KEY(year,product_key,partner_key,flow_key),
  UNIQUE(source_key,source_row)
) STRICT;
CREATE TABLE fact_comtrade_world (
  year INTEGER NOT NULL REFERENCES dim_year(year),
  product_key TEXT NOT NULL REFERENCES dim_hs_product(product_key),
  flow_key TEXT NOT NULL REFERENCES dim_flow(flow_key) CHECK(flow_key IN ('M','X')),
  source_key TEXT NOT NULL REFERENCES dim_source(source_key),
  source_row INTEGER NOT NULL CHECK(source_row>0),
  trade_value_usd_milli INTEGER NOT NULL CHECK(trade_value_usd_milli>=0),
  net_weight_kg_milli INTEGER CHECK(net_weight_kg_milli>=0),
  net_weight_estimated INTEGER NOT NULL CHECK(net_weight_estimated IN (0,1)),
  quantity_milli INTEGER CHECK(quantity_milli>=0),
  quantity_unit_code INTEGER NOT NULL,
  quantity_estimated INTEGER NOT NULL CHECK(quantity_estimated IN (0,1)),
  is_reported INTEGER NOT NULL CHECK(is_reported IN (0,1)),
  is_aggregate INTEGER NOT NULL CHECK(is_aggregate IN (0,1)),
  PRIMARY KEY(year,product_key,flow_key),
  UNIQUE(source_key,source_row)
) STRICT;
CREATE TABLE fact_report_partner_trade (
  year INTEGER NOT NULL REFERENCES dim_year(year),
  report_group_key TEXT NOT NULL REFERENCES dim_report_product_group(report_group_key),
  partner_key TEXT NOT NULL REFERENCES dim_partner(partner_key),
  flow_key TEXT NOT NULL REFERENCES dim_flow(flow_key) CHECK(flow_key IN ('M','X')),
  trade_value_million_mad INTEGER NOT NULL CHECK(trade_value_million_mad>=0),
  partner_is_residual INTEGER NOT NULL CHECK(partner_is_residual IN (0,1)),
  source_key TEXT NOT NULL REFERENCES dim_source(source_key),
  source_table TEXT NOT NULL, printed_page INTEGER NOT NULL,
  source_row INTEGER NOT NULL,
  PRIMARY KEY(year,report_group_key,partner_key,flow_key),
  UNIQUE(source_key,source_row)
) STRICT;
CREATE TABLE fact_sector_export (
  year INTEGER NOT NULL REFERENCES dim_year(year),
  sector_key TEXT NOT NULL REFERENCES dim_sector_series(sector_key),
  export_value_million_mad INTEGER NOT NULL CHECK(export_value_million_mad>=0),
  source_key TEXT NOT NULL REFERENCES dim_source(source_key),
  source_table TEXT NOT NULL, printed_page INTEGER NOT NULL, source_row INTEGER NOT NULL,
  PRIMARY KEY(year,sector_key), UNIQUE(source_key,source_row)
) STRICT;
CREATE TABLE fact_vehicle_production (
  year INTEGER NOT NULL REFERENCES dim_year(year),
  country_key TEXT NOT NULL REFERENCES dim_partner(partner_key),
  vehicles_produced INTEGER NOT NULL CHECK(vehicles_produced>=0),
  scope TEXT NOT NULL, source_key TEXT NOT NULL REFERENCES dim_source(source_key), source_row INTEGER NOT NULL,
  PRIMARY KEY(year,country_key,scope), UNIQUE(source_key,source_row)
) STRICT;
CREATE TABLE fact_industrial_milestone (
  project_key TEXT NOT NULL REFERENCES dim_project(project_key),
  event_date TEXT NOT NULL, year INTEGER NOT NULL REFERENCES dim_year(year),
  event_status TEXT NOT NULL, capacity_value INTEGER NOT NULL CHECK(capacity_value>=0),
  capacity_unit TEXT NOT NULL, capacity_status TEXT NOT NULL,
  source_key TEXT NOT NULL REFERENCES dim_source(source_key),
  capacity_source_url TEXT NOT NULL, note TEXT NOT NULL, source_row INTEGER NOT NULL,
  PRIMARY KEY(project_key,event_date,event_status), UNIQUE(source_key,source_row),
  CHECK(substr(event_date,1,4)=CAST(year AS TEXT))
) STRICT;
CREATE TABLE audit_report_partition_total (
  year INTEGER NOT NULL REFERENCES dim_year(year),
  flow_key TEXT NOT NULL REFERENCES dim_flow(flow_key),
  report_group_key TEXT NOT NULL REFERENCES dim_report_product_group(report_group_key),
  published_total_million_mad INTEGER NOT NULL CHECK(published_total_million_mad>=0),
  source_table TEXT NOT NULL,
  PRIMARY KEY(year,flow_key,report_group_key)
) STRICT;
CREATE TABLE audit_pipeline_run (
  check_name TEXT PRIMARY KEY NOT NULL, status TEXT NOT NULL CHECK(status IN ('PASS','WARN')),
  observed TEXT NOT NULL, expected TEXT NOT NULL
) STRICT;
CREATE INDEX ix_caf_partner_year ON fact_morocco_caf_import(partner_key,year);
CREATE INDEX ix_ct_partner_year ON fact_comtrade_bilateral(partner_key,year);
CREATE INDEX ix_ct_product_year ON fact_comtrade_bilateral(product_key,year,flow_key);
