"""Exact parsing and post-load KPI/quality gates."""
from decimal import Decimal, InvalidOperation
from datetime import date

def milli(s: str, nullable: bool=False):
    if s=="" and nullable: return None
    try: val=Decimal(s.strip().replace(",","."))
    except InvalidOperation as e: raise ValueError(f"Invalid numeric field: {s!r}") from e
    x=val*1000
    if not x.is_finite() or x!=x.to_integral_value() or x<0: raise ValueError(f"Invalid 3-decimal nonnegative field: {s!r}")
    return int(x)

def nonnegative_int(s):
    val=milli(str(s))
    if val%1000: raise ValueError(f"Noninteger: {s}")
    return val//1000

def flag(s):
    if s not in ("True","False"): raise ValueError(f"Invalid boolean: {s!r}")
    return int(s=="True")

EXPECTED_COUNTS={
    "fact_morocco_caf_import":5888, "fact_comtrade_bilateral":1309,
    "fact_comtrade_world":30, "fact_report_partner_trade":72,
    "fact_sector_export":60, "fact_vehicle_production":6,
    "fact_industrial_milestone":3,
}

def quality(conn):
    result=[]
    def check(name, observed, expected, ok):
        if not ok: raise AssertionError(f"{name}: {observed!r} != {expected!r}")
        result.append((name,"PASS",str(observed),str(expected)))
    integrity=conn.execute("PRAGMA integrity_check").fetchone()[0]
    check("sqlite_integrity",integrity,"ok",integrity=="ok")
    fk=conn.execute("PRAGMA foreign_key_check").fetchall()
    check("foreign_key_violations",len(fk),0,not fk)
    for table,expected in EXPECTED_COUNTS.items():
        n=conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        check(f"count_{table}",n,expected,n==expected)
    actual=conn.execute("SELECT COUNT(*), MAX(ABS(difference_usd_milli)) FROM v_comtrade_world_reconciliation").fetchone()
    check("world_reconciliation_groups",actual[0],30,actual[0]==30)
    check("world_reconciliation_max_error_milli_usd",actual[1],"<=100",actual[1]<=100)
    actual=conn.execute("SELECT COUNT(*), MAX(ABS(difference_million_mad)) FROM v_report_partition_reconciliation").fetchone()
    check("report_partition_groups",actual[0],12,actual[0]==12)
    check("report_partition_max_error_million_mad",actual[1],"<=1",actual[1]<=1)
    n=conn.execute("SELECT COUNT(*) FROM fact_comtrade_bilateral WHERE partner_key='UN:0'").fetchone()[0]
    check("world_rows_in_bilateral",n,0,n==0)
    hs=conn.execute("SELECT parent_product_key FROM dim_hs_product WHERE product_key='H6:870380'").fetchone()
    check("ev_hs_parent",hs[0],"H6:8703",hs[0]=="H6:8703")
    n=conn.execute("SELECT COUNT(*) FROM fact_comtrade_world WHERE year=2025").fetchone()[0]
    check("unavailable_2025_world_rows",n,0,n==0)
    zero=conn.execute("SELECT COUNT(*) FROM fact_morocco_caf_import WHERE net_weight_kg_milli=0").fetchone()[0]
    result.append(("office_zero_weight","WARN",str(zero),"retain reported values; exclude from unit-value measures"))
    r=conn.execute("SELECT COUNT(*) FROM map_partner_source WHERE match_status='unmapped'").fetchone()[0]
    result.append(("unmapped_partner_labels","WARN",str(r),"retain source-specific labels; no forced mapping"))
    result.append(("coverage_gap","WARN","monthly Office export unavailable; 2025 detailed Comtrade absent","never impute zero; display coverage"))
    return result
