"""Build a fresh local SQLite database and Power BI-ready CSVs from a pinned archive."""
from __future__ import annotations
import argparse
import csv
import json
import os
from pathlib import Path
import sqlite3
from contextlib import closing
import tempfile
import pandas as pd

from .extract import Foundation
from .transform import prepare
from .validate import quality, EXPECTED_COUNTS

ROOT=Path(__file__).resolve().parents[1]
DIMENSIONS=["dim_year","dim_source","dim_partner","map_partner_source","dim_hs_product","dim_flow","dim_report_product_group","dim_sector_series","dim_project"]
FACTS=list(EXPECTED_COUNTS)
AUDIT=["audit_report_partition_total"]
VIEWS=["v_comtrade_world_reconciliation","v_report_partition_reconciliation","v_caf_hs4_partner","v_caf_hs4_exposure","v_caf_concentration","v_comtrade_exposure","v_comtrade_concentration","v_industry_overview","v_report_market_exposure"]

def load_database(archive: Path, destination: Path, overwrite=False):
    if destination.exists() and not overwrite:
        raise FileExistsError(f"{destination} exists; use --rebuild to replace generated files")
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        work=Path(tmp)/"automotive.db"
        f=Foundation(archive)
        try: rows=prepare(f)
        finally: f.close()
        db=sqlite3.connect(work)
        try:
            db.executescript((ROOT/"database/schema.sql").read_text(encoding="utf-8"))
            with db:
                for table in DIMENSIONS+FACTS+AUDIT:
                    values=rows[table]
                    placeholders=",".join("?" for _ in values[0])
                    db.executemany(f"INSERT INTO {table} VALUES ({placeholders})",values)
                db.executescript((ROOT/"database/analytical_views.sql").read_text(encoding="utf-8"))
                checks=quality(db)
                db.executemany("INSERT INTO audit_pipeline_run VALUES (?,?,?,?)",checks)
            # Test integrity after transaction commits.
            assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
        finally: db.close()
        os.replace(work,destination)
    return checks

def export_csv(db,query,path):
    # Standard CSV to retain scaled integer values exactly; nullable integers do not
    # become floats during pandas inference. BOM for UTF-8 Power Query compatibility.
    with path.open("w",encoding="utf-8-sig",newline="") as file:
        cur=db.execute(query)
        writer=csv.writer(file)
        writer.writerow([c[0] for c in cur.description]);writer.writerows(cur)

def export_outputs(database: Path, gold: Path, processed: Path):
    gold.mkdir(parents=True,exist_ok=True);processed.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(database)) as conn:
        for table in [x for x in DIMENSIONS if x!="map_partner_source"]+FACTS+AUDIT:
            export_csv(conn,f"SELECT * FROM {table} ORDER BY 1,2" if table!="dim_year" else "SELECT * FROM dim_year ORDER BY year",gold/f"{table}.csv")
        for table in ["map_partner_source","audit_pipeline_run"]+VIEWS:
            export_csv(conn,f"SELECT * FROM {table} ORDER BY 1,2",processed/f"{table}.csv")
        # pandas is used for a coverage profile and for verifying dimensions/typed tables;
        # retained exact numeric fields for database loading and export are Python integers.
        frames=[]
        for fact in FACTS:
            df=pd.read_sql_query(f"SELECT year FROM {fact}",conn)
            profile=df.groupby("year",dropna=False).size().reset_index(name="rows")
            profile.insert(0,"fact_table",fact);frames.append(profile)
        pd.concat(frames,ignore_index=True).to_csv(processed/"fact_year_coverage.csv",index=False,encoding="utf-8-sig")
        checks=pd.read_sql_query("SELECT * FROM audit_pipeline_run",conn)
        counts={t:conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in FACTS}
        result={"fact_counts":counts,"total_observations":sum(counts.values()),
                "quality_passes":int((checks.status=="PASS").sum()),
                "warnings":checks[checks.status=="WARN"].to_dict(orient="records"),
                "sqlite_version":sqlite3.sqlite_version,"pandas_version":pd.__version__}
        (processed/"quality_summary.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
        return result

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--archive",type=Path,default=ROOT/"data/raw/Morocco_Automotive_Data_Foundation_v0.2.zip")
    ap.add_argument("--database",type=Path,default=ROOT/"database/automotive.db")
    ap.add_argument("--gold",type=Path,default=ROOT/"data/gold")
    ap.add_argument("--processed",type=Path,default=ROOT/"data/processed")
    ap.add_argument("--rebuild",action="store_true",help="Explicitly replace generated database and exported tables")
    args=ap.parse_args()
    # Avoid accidentally replacing a user's existing generated files.
    if not args.rebuild and (args.database.exists() or any(args.gold.glob("*.csv")) or any(args.processed.glob("*.csv"))):
        ap.error("Generated output already exists; use --rebuild or choose fresh output paths")
    load_database(args.archive,args.database,args.rebuild)
    result=export_outputs(args.database,args.gold,args.processed)
    print(json.dumps(result,indent=2))

if __name__=="__main__": main()
