
import argparse
import csv
import sqlite3
import uuid
from contextlib import closing
from pathlib import Path

TABLES = (
    "dim_year", "dim_partner", "dim_hs_product", "dim_flow", "dim_source",
    "dim_report_product_group", "dim_sector_series", "dim_project",
    "fact_morocco_caf_import", "fact_comtrade_bilateral",
    "fact_comtrade_world", "fact_report_partner_trade", "fact_sector_export",
    "fact_vehicle_production", "fact_industrial_milestone",
    "audit_report_partition_total",
)
EXPECTED_FACT_COUNTS = {
    "fact_morocco_caf_import": 5888, "fact_comtrade_bilateral": 1309,
    "fact_comtrade_world": 30, "fact_report_partner_trade": 72,
    "fact_sector_export": 60, "fact_vehicle_production": 6,
    "fact_industrial_milestone": 3, "audit_report_partition_total": 12,
}
HIDDEN = {"source_row", "source_table", "printed_page"}

def m_string(value):
    return '"' + str(value).replace("#", "#(#)").replace('"', '""') + '"'

def types_for(name, declared):
    if name == "event_date":
        return "dateTime", "type datetime"
    if declared.upper() == "INTEGER":
        return "int64", "Int64.Type"
    if declared.upper() == "TEXT":
        return "string", "type text"
    raise ValueError(f"Unsupported SQLite column: {name} ({declared})")

def read_model(root):
    gold = root / "data" / "gold"
    database = root / "database" / "automotive.db"
    rel_path = root / "powerbi" / "relationships.csv"
    with rel_path.open(encoding="utf-8-sig", newline="") as f:
        relations = list(csv.DictReader(f))
    if len(relations) != 31:
        raise ValueError("Expected 31 relationships from the v0.3 map")
    model, records = {}, {}
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as db:
        for name in TABLES:
            schema = db.execute(f'PRAGMA table_info("{name}")').fetchall()
            if not schema:
                raise ValueError(f"Missing SQL table {name}")
            columns = [(r[1], *types_for(r[1], r[2])) for r in schema]
            with (gold / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames != [c[0] for c in columns]:
                    raise ValueError(f"CSV schema mismatch: {name}")
                rows = list(reader)
            if any(None in row or None in row.values() for row in rows):
                raise ValueError(f"Malformed CSV rows: {name}")
            count = db.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
            if count != len(rows) or (name in EXPECTED_FACT_COUNTS and count != EXPECTED_FACT_COUNTS[name]):
                raise ValueError(f"Row count mismatch: {name}")
            model[name] = columns
            records[name] = rows
    seen = set()
    for rel in relations:
        one, oc, many, mc = (rel[k] for k in ("one_table","one_column","many_table","many_column"))
        key = (one, oc, many, mc)
        if key in seen or rel["cardinality"] != "one-to-many" or rel["direction"] != "single" or rel["active"] != "true":
            raise ValueError(f"Unexpected relationship: {key}")
        seen.add(key)
        if not one.startswith("dim_") or many.startswith("dim_"):
            raise ValueError(f"Unexpected relationship direction: {key}")
        one_type = dict((c[0], c[1]) for c in model[one])[oc]
        many_type = dict((c[0], c[1]) for c in model[many])[mc]
        if one_type != many_type:
            raise ValueError(f"Key type mismatch: {key}")
        values = {r[oc] for r in records[one]}
        if "" in values or len(values) != len(records[one]):
            raise ValueError(f"Nonunique or blank dimension key: {key}")
        if not {r[mc] for r in records[many]} <= values:
            raise ValueError(f"Unmatched relationship keys: {key}")
    return gold, model, records, relations

def generate_tmdl(gold, model, relations):
    lines = ["createOrReplace", ""]
    for name, columns in model.items():
        lines.append(f"\ttable {name}")
        for col, dtype, _ in columns:
            lines += ["", f"\t\tcolumn {col}", f"\t\t\tdataType: {dtype}",
                      "\t\t\tsummarizeBy: none", f"\t\t\tsourceColumn: {col}"]
            if col in HIDDEN:
                lines.append("\t\t\tisHidden")
            if dtype == "dateTime":
                lines.append("\t\t\tformatString: yyyy-MM-dd")
            elif dtype == "int64":
                lines.append("\t\t\tformatString: 0")
        path = m_string(gold / (name + ".csv"))
        column_list = ", ".join("{" + m_string(col) + ", " + mt + "}" for col, _, mt in columns)
        lines += ["", f"\t\tpartition {name} = m", "\t\t\tmode: import", "\t\t\tsource =",
                  "\t\t\t\tlet",
                  f'\t\t\t\t\tRaw = Csv.Document(File.Contents({path}), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
                  '\t\t\t\t\tHeaders = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),',
                  '\t\t\t\t\tNulls = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),',
                  f'\t\t\t\t\tTyped = Table.TransformColumnTypes(Nulls, {{{column_list}}}, "en-US")',
                  "\t\t\t\tin", "\t\t\t\t\tTyped", ""]
    for rel in relations:
        one, oc, many, mc = (rel[k] for k in ("one_table","one_column","many_table","many_column"))
        rid = uuid.uuid5(uuid.NAMESPACE_URL, f"morocco-automotive:{many}.{mc}->{one}.{oc}")
        # Native defaults: active, many-to-one, one-direction (one filters many).
        lines += [f"\trelationship {rid}", f"\t\tfromColumn: {many}.{mc}",
                  f"\t\ttoColumn: {one}.{oc}", ""]
    return "\n".join(lines) + "\n"

def generate_dax(records):
    parts = ['EVALUATE', 'UNION(']
    for i, (name, rows) in enumerate(records.items()):
        comma = "," if i < len(records) - 1 else ""
        parts.append(f'    ROW("Table", "{name}", "ExpectedRows", {len(rows)}, "ActualRows", COUNTROWS(\'{name}\')){comma}')
    parts += [")", 'ORDER BY [Table]', ""]
    return "\n".join(parts)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args()
    root = args.root.resolve()
    gold, model, records, relations = read_model(root)
    output = root / "data" / "processed"
    output.mkdir(parents=True, exist_ok=True)
    tmdl = output / "powerbi_model.local.tmdl"
    dax = output / "powerbi_verify_rows.dax"
    tmdl.write_text(generate_tmdl(gold, model, relations), encoding="utf-8")
    dax.write_text(generate_dax(records), encoding="utf-8")
    print(f"Validated {len(model)} tables, {len(relations)} relationships, "
          f"{sum(len(records[t]) for t in TABLES if t.startswith('fact_')):,} fact rows.")
    print(f"TMDL: {tmdl}")
    print(f"DAX verification: {dax}")
    print("No source files changed. Apply the TMDL only to a new blank Power BI report.")

if __name__ == "__main__":
    main()
