"""Regression tests using only unittest, Python and the actual private input archive."""
import csv
import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path

from src.load import ROOT, load_database, export_outputs, FACTS
from src.extract import Foundation
from src.transform import OFFICE_FILE
from src.query import statements
from src.validate import milli, flag

class PipelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.path=Path(cls.tmp.name)
        cls.dbfile=cls.path/"automotive.db"
        cls.archive=ROOT/"data/raw/Morocco_Automotive_Data_Foundation_v0.2.zip"
        load_database(cls.archive,cls.dbfile)
        cls.result=export_outputs(cls.dbfile,cls.path/"gold",cls.path/"processed")
        cls.db=sqlite3.connect(cls.dbfile)
        cls.db.execute("PRAGMA foreign_keys=ON")

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.tmp.cleanup()

    def scalar(self,query,args=()):
        return self.db.execute(query,args).fetchone()[0]

    def test_exact_milli_parser(self):
        self.assertEqual(milli("1685,218"),1685218)
        self.assertEqual(milli("4819832996.008"),4819832996008)
        self.assertIsNone(milli("",True))
        for bad in ["-0.01","1.0001","NaN","Inf",""]:
            with self.assertRaises(ValueError): milli(bad)
        with self.assertRaises(ValueError): flag("maybe")

    def test_counts_and_totals(self):
        self.assertEqual(self.result["total_observations"],7368)
        self.assertEqual(self.result["fact_counts"]["fact_morocco_caf_import"],5888)
        self.assertEqual(self.scalar("PRAGMA integrity_check"),"ok")
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(),[])
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM v_comtrade_world_reconciliation"),30)
        self.assertLessEqual(self.scalar("SELECT MAX(ABS(difference_usd_milli)) FROM v_comtrade_world_reconciliation"),100)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM v_report_partition_reconciliation"),12)
        self.assertLessEqual(self.scalar("SELECT MAX(ABS(difference_million_mad)) FROM v_report_partition_reconciliation"),1)

    def test_primary_key_rejects_duplicate(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO fact_morocco_caf_import SELECT * FROM fact_morocco_caf_import LIMIT 1")
        self.db.rollback()

    def test_foreign_key_rejects_orphan(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO fact_vehicle_production VALUES (2026,'invalid',1,'test',?,999)",("reference/morocco_vehicle_production.csv",))
        self.db.rollback()

    def test_scope_grain_and_missing_values(self):
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM fact_comtrade_bilateral WHERE partner_key='UN:0'"),0)
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM fact_comtrade_world WHERE year=2025"),0)
        self.assertIsNone(self.scalar("SELECT vehicles_produced FROM v_industry_overview WHERE year=2020"))
        self.assertEqual(self.scalar("SELECT vehicles_produced FROM v_industry_overview WHERE year=2025"),501965)
        self.assertEqual(self.scalar("SELECT automotive_exports_million_mad FROM v_industry_overview WHERE year=2025"),159228)
        self.assertEqual(self.scalar("SELECT parent_product_key FROM dim_hs_product WHERE product_key='H6:870380'"),"H6:8703")
        self.assertEqual(self.scalar("SELECT COUNT(*) FROM dim_partner WHERE partner_type='unmapped'"),1)

    def test_known_office_china_share(self):
        self.assertAlmostEqual(self.scalar("SELECT share FROM v_caf_hs4_exposure WHERE year=2025 AND hs4_code='8708' AND partner_key='UN:156'"),0.08143744161994083,places=12)
        self.assertAlmostEqual(self.scalar("SELECT world_share FROM v_comtrade_exposure WHERE year=2024 AND product_key='H6:850760' AND flow_key='M' AND partner_key='UN:156'"),0.8269495679551592,places=12)

    def test_gold_counts_and_exact_currency(self):
        for fact in FACTS:
            with (self.path/"gold"/f"{fact}.csv").open(encoding="utf-8-sig",newline="") as f:
                rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),self.result["fact_counts"][fact])
        with (self.path/"gold/fact_morocco_caf_import.csv").open(encoding="utf-8-sig",newline="") as f:
            v=sum(int(r["trade_value_mad_milli"]) for r in csv.DictReader(f))
        self.assertEqual(v,self.scalar("SELECT SUM(trade_value_mad_milli) FROM fact_morocco_caf_import"))

    def test_office_year_totals_match_original(self):
        f=Foundation(self.archive)
        try: rows=f.csv(OFFICE_FILE,";")
        finally: f.close()
        for year in (2024,2025):
            subset=[r for r in rows if int(r["Année"])==year]
            total=sum(milli(r["Valeur DHS"]) for r in subset)
            weight=sum(milli(r["Poids en KG"]) for r in subset)
            actual=self.db.execute("SELECT SUM(trade_value_mad_milli),SUM(net_weight_kg_milli) FROM fact_morocco_caf_import WHERE year=?",(year,)).fetchone()
            self.assertEqual(actual,(total,weight))
            self.assertEqual(self.scalar("SELECT COUNT(*) FROM fact_morocco_caf_import WHERE year=?",(year,)),len(subset))

    def test_all_analysis_queries_run(self):
        for file in sorted((ROOT/"sql").glob("*.sql")):
            for sql in statements(file.read_text(encoding="utf-8")):
                self.assertTrue(self.db.execute(sql).fetchall(),file.name)

    def test_powerbi_relationship_spec_matches_database(self):
        path=ROOT/"powerbi/relationships.csv"
        with path.open(encoding="utf-8-sig",newline="") as f:
            rels=list(csv.DictReader(f))
        self.assertEqual(len(rels),31)
        for r in rels:
            one,a,many,b=(r["one_table"],r["one_column"],r["many_table"],r["many_column"])
            self.assertTrue(one.startswith("dim_"))
            self.assertIn(r["many_table"],FACTS+["audit_report_partition_total"])
            self.assertEqual(r["direction"],"single")
            self.assertEqual(self.scalar(f"SELECT COUNT(*)-COUNT(DISTINCT {a}) FROM {one}"),0)
            self.assertEqual(self.scalar(f"SELECT COUNT(*) FROM {many} f LEFT JOIN {one} d ON f.{b}=d.{a} WHERE d.{a} IS NULL"),0)

    def test_rebuild_requires_explicit_flag(self):
        with self.assertRaises(FileExistsError): load_database(self.archive,self.dbfile)
        load_database(self.archive,self.path/"rebuild.db")
        with closing(sqlite3.connect(self.path/"rebuild.db")) as b:
            for fact in FACTS:
                self.assertEqual(self.db.execute(f"SELECT * FROM {fact} ORDER BY 1,2,3").fetchall(),
                                 b.execute(f"SELECT * FROM {fact} ORDER BY 1,2,3").fetchall())

if __name__=="__main__": unittest.main()
