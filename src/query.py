"""Run the reviewed SQL analysis files locally with Python; no SQLite GUI needed."""
from pathlib import Path
import argparse, sqlite3
ROOT=Path(__file__).resolve().parents[1]

def statements(text):
    buf=""
    for line in text.splitlines(keepends=True):
        buf+=line
        if sqlite3.complete_statement(buf):
            yield buf;buf=""
    if buf.strip() and not all(x.strip().startswith("--") for x in buf.strip().splitlines()):
        raise ValueError("Incomplete SQL statement")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("analysis",choices=["trade_analysis","supply_chain_risk","market_analysis"])
    args=parser.parse_args()
    with closing(sqlite3.connect((ROOT/"database/automotive.db").as_uri()+"?mode=ro",uri=True)) as db:
        for i,sql in enumerate(statements((ROOT/"sql"/(args.analysis+".sql")).read_text(encoding="utf-8")),1):
            cur=db.execute(sql)
            print(f"\nQuery {i}")
            print(" | ".join(x[0] for x in cur.description))
            for row in cur: print(" | ".join("" if x is None else str(x) for x in row))

if __name__=="__main__": main()
