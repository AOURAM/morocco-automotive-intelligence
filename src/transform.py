"""Create typed relational rows, with explicit country concordance and source lineage."""
from __future__ import annotations
import json
from datetime import date
from .validate import milli, flag, nonnegative_int

# Explicit hand-reviewed label → UN partner code; use the source's precise active area,
# not an ISO join that could collapse historical areas or "Other Asia, nes".
OFFICE_MAP = {
"AFRIQUE DU SUD":710,"ALBANIE":8,"ALGERIE":12,"ALLEMAGNE":276,"ANDORRE":20,
"ARABIE SAOUDITE":682,"ARGENTINE":32,"ARMENIE":51,"AUSTRALIE":36,"AUTRICHE":40,
"BAHREIN":48,"BELARUS":112,"BELGIQUE":56,"BOSNIE-HERZEGOVINE":70,"BRESIL":76,
"BULGARIE":100,"CAMBODGE":116,"CANADA":124,"CHINE":156,"COTE D'IVOIRE":384,
"CROATIE":191,"DANEMARK":208,"EGYPTE":818,"EMIRATS ARABES UNIS":784,
"ERYTHREE":232,"ESPAGNE":724,"ESTONIE":233,"ETATS-UNIS":842,
"FEDERATION DE RUSSIE":643,"FINLANDE":246,"FRANCE":251,"GEORGIE":268,
"GIBRALTAR":292,"GRECE":300,"GUERNESEY":831,"GUINEE":324,"HONDURAS":340,
"HONG KONG":344,"HONGRIE":348,"ILES MINEURES ELOIGNEES DES ETATS-UNIS":581,
"ILES SALOMON":90,"INDE":699,"INDONESIE":360,"IRLANDE":372,"ISLANDE":352,
"ITALIE":380,"Israël":376,"JAPON":392,"KAZAKHSTAN":398,"KOWEIT":414,
"L'ETAT PLURINATIONAL DE BOLIVIE":68,"LETTONIE":428,"LIBAN":422,"LIECHTENSTEIN":438,
"LITUANIE":440,"LUXEMBOURG":442,"MACAO":446,"MACEDOINE":807,"MALAISIE":458,
"MALTE":470,"MAURITANIE":478,"MAYOTTE":175,"MEXIQUE":484,"NEPAL":524,
"NIGER":562,"NIUE":570,"NORVEGE":579,"OMAN":512,"PAKISTAN":586,
"PANAMA":591,"PAYS-BAS":528,"PEROU":604,"PHILIPPINES":608,"POLOGNE":616,
"PORTO RICO":630,"PORTUGAL":620,"PROVINCE DE CHINE TAIWAN":158,"QATAR":634,
"REPUBLIQUE DE COREE":410,"REPUBLIQUE DE MOLDOVA":498,"REPUBLIQUE TCHEQUE":203,
"ROUMANIE":642,"ROYAUME-UNI":826,"SENEGAL":686,"SERBIE":688,"SIERRA LEONE":694,
"SINGAPOUR":702,"SLOVAQUIE":703,"SLOVENIE":705,"SOUDAN":729,"SRI LANKA":144,
"SUEDE":752,"SUISSE":757,"SURINAME":740,"SWAZILAND":748,"THAILANDE":764,
"TUNISIE":788,"TURKMENISTAN":795,"TURQUIE":792,"UKRAINE":804,"VIET NAM":704,
}
REPORT_MAP = {"Spain":724,"France":251,"Romania":642,"China":156,"Portugal":620,
              "Germany":276,"Italy":380,"Turkiye":792,"Czechia":203,"United Kingdom":826}
OFFICE_FILE="raw/morocco/Morocco_Office_des_Changes_HS87_CAF_Imports_2024_2025.csv"
CT_FILE="reference/comtrade_annual_trade.csv"
REPORT_FILE="reference/morocco_annual_report_partner_trade.csv"
SECTOR_FILE="reference/morocco_sector_exports_2014_2025.csv"
PROD_FILE="reference/morocco_vehicle_production.csv"
PROJECT_FILE="reference/industrial_project_milestones.csv"
GROUPS={
"passenger_vehicle_parts":("Passenger vehicle parts","Official report category; not exact HS8708."),
"passenger_cars":("Passenger cars","Official report category; not exact HS8703."),
"insulated_electrical_wires_cables":("Insulated electrical wires/cables","Includes wider applications; not exact HS854430."),
}
SECTORS=[
("automotive_sector","Automotive sector","sector_total"),("construction","Vehicle construction","subsector"),
("wiring","Wiring","subsector"),("powertrain","Powertrain","subsector"),
("all_exports","All Moroccan exports","national_total"),
]

def prepare(f):
    t={}
    def add(name,row): t.setdefault(name,[]).append(tuple(row))
    for year in range(2014,2027): add("dim_year",(year,))
    for r in f.csv("source_catalog.csv"):
        add("dim_source",(r["file"],r["source"],r["file"],r["url"],r["coverage"],r["grain"],r["units"],r["notes"],r["access_date"],"private_pending_review"))
    for item in [("M","Imports (UN/report)"),("X","Exports (UN/report)"),("M_CAF","CAF imports (Office des Changes detail)")]:
        add("dim_flow",item)
    for k,(n,s) in GROUPS.items(): add("dim_report_product_group",(k,n,s))
    for row in SECTORS: add("dim_sector_series",row)
    refs={int(r["partner_code"]):r for r in f.csv("reference/comtrade_partner_codes.csv")}
    partner_keys=set()
    def un_partner(code, origin="UN"):
        code=int(code); key=f"UN:{code}"
        if key not in partner_keys:
            r=refs[code]; name=r["partner_name"].strip(); iso=r["iso3"].strip()
            kind="world" if code==0 else ("residual" if "nes" in name.lower() else ("group" if flag(r["is_group"]) else "area"))
            iso=iso if kind=="area" and len(iso)==3 and iso.isalpha() else None
            add("dim_partner",(key,name,code,iso,kind)); partner_keys.add(key)
        return key
    source_map={}
    def partner(system,label,code=None,residual=False):
        kk=(system,label)
        if kk in source_map: return source_map[kk]
        if code is not None: key=un_partner(code); status="official_code" if system=="UN" else "reviewed_label"
        else:
            key=f"{system}:{label}"; status="source_residual" if residual else "unmapped"
            add("dim_partner",(key,label,None,None,"residual" if residual else "unmapped")); partner_keys.add(key)
        add("map_partner_source",(system,label,key,status)); source_map[kk]=key
        return key
    # Keep observed keys only; reference source itself still contains all 310 areas.
    un_partner(504)
    for r in f.csv("reference/product_scope.csv"):
        hs=r["hs_code"]; add("dim_hs_product",(f"H6:{hs}","H6",hs,int(r["hs_level"]),r["category"],hs[:4],r["scope_note"],"H6:8703" if hs=="870380" else None))
    office=f.csv(OFFICE_FILE,";")
    labels={}
    for i,r in enumerate(office,1):
        code=r["Code du produit SH"]; label=r["Libellé du produit SH"]; country=r["Libellé du pays"]
        if code in labels and labels[code]!=label: raise ValueError(f"Ambiguous Office HS description: {code}")
        if code not in labels:
            labels[code]=label
            add("dim_hs_product",(f"ODC_HS10:{code}","ODC_HS10",code,10,label,code[:4],"Morocco national HS10 nomenclature; compare only within this source.",None))
        if r["Libellé du flux"]!="Importations CAF": raise ValueError("Unexpected Office flow")
        pk=partner("ODC",country,OFFICE_MAP.get(country),country=="AUTRES PAYS")
        add("fact_morocco_caf_import",(int(r["Année"]),f"ODC_HS10:{code}",pk,"M_CAF",OFFICE_FILE,i,country,label,milli(r["Valeur DHS"]),milli(r["Poids en KG"])))
    # Read raw JSON rather than treating a transformed CSV as the primary trade source.
    ct_csv={}
    for r in f.csv(CT_FILE):
        k=(int(r["year"]),r["hs_code"],r["flow"],int(r["partner_code"]))
        if k in ct_csv: raise ValueError(f"Duplicate reference trade key: {k}")
        ct_csv[k]=r
    from decimal import Decimal
    for name in sorted(f.names):
        if not name.startswith("raw/un_comtrade/20") or not name.endswith(".json"): continue
        payload=json.loads(f.read(name),parse_float=Decimal)
        if payload.get("error") or payload["count"]!=len(payload["data"]): raise ValueError(f"API response anomaly: {name}")
        for i,r in enumerate(payload["data"],1):
            k=(r["refYear"],r["cmdCode"],r["flowCode"],r["partnerCode"])
            if r["reporterCode"]!=504 or r["classificationCode"]!="H6" or r["freqCode"]!="A" or r["partner2Code"]!=0 or r["customsCode"]!="C00" or r["motCode"]!=0:
                raise ValueError(f"Unexpected API grain: {k}")
            ref=ct_csv.pop(k)
            money=milli(str(r["primaryValue"]))
            # Cross-check the converted table with the unmodified API response.
            numeric_pairs=[("primaryValue","trade_value_usd"),("netWgt","net_weight_kg"),("qty","quantity")]
            for raw_col,csv_col in numeric_pairs:
                raw_val=r[raw_col]
                a=milli("" if raw_val is None else str(raw_val),nullable=True)
                b=milli(ref[csv_col],nullable=True)
                if a!=b: raise ValueError(f"API/CSV mismatch {k}/{csv_col}")
            flags=[("isNetWgtEstimated","net_weight_estimated"),("isQtyEstimated","quantity_estimated"),("isReported","is_reported"),("isAggregate","is_aggregate")]
            if any(int(r[a])!=flag(ref[b]) for a,b in flags) or r["qtyUnitCode"]!=int(ref["quantity_unit_code"]):
                raise ValueError(f"API/CSV flag mismatch {k}")
            year,code,flow,pc=k; pk=partner("UN",str(pc),pc)
            tail=(flow,name,i,money,milli("" if r["netWgt"] is None else str(r["netWgt"]),True),
                  int(r["isNetWgtEstimated"]),milli("" if r["qty"] is None else str(r["qty"]),True),
                  r["qtyUnitCode"],int(r["isQtyEstimated"]),int(r["isReported"]),int(r["isAggregate"]))
            if pc==0: add("fact_comtrade_world",(year,f"H6:{code}",*tail))
            else: add("fact_comtrade_bilateral",(year,f"H6:{code}",pk,*tail))
    if ct_csv: raise ValueError(f"Unmatched Comtrade reference rows: {len(ct_csv)}")
    for i,r in enumerate(f.csv(REPORT_FILE),1):
        res=flag(r["partner_is_residual"]); pk=partner("REPORT",r["partner"],REPORT_MAP.get(r["partner"]),bool(res))
        add("fact_report_partner_trade",(int(r["year"]),r["report_product_group"],pk,r["flow"],
            nonnegative_int(r["trade_value_million_mad"]),res,REPORT_FILE,r["source_table"],int(r["printed_page"]),i))
    for i,r in enumerate(f.csv(SECTOR_FILE),1):
        add("fact_sector_export",(int(r["year"]),r["series"],nonnegative_int(r["export_value_million_mad"]),SECTOR_FILE,r["source_table"],int(r["printed_page"]),i))
    for i,r in enumerate(f.csv(PROD_FILE),1):
        if int(r["reporter_code"])!=504: raise ValueError("Unexpected production reporter")
        add("fact_vehicle_production",(int(r["year"]),un_partner(504),nonnegative_int(r["vehicles_produced"]),r["scope"],PROD_FILE,i))
    for i,r in enumerate(f.csv(PROJECT_FILE),1):
        event=date.fromisoformat(r["event_date"]); key=f"PROJECT:{i:03d}"
        add("dim_project",(key,r["project"],r["location"],r["investor"],r["technology"]))
        source=f"{PROJECT_FILE}#{i}"
        add("dim_source",(source,("BTR","COBCO","African Development Bank")[i-1],PROJECT_FILE,r["source_url"],str(event.year),"documented event",r["capacity_unit"],r["note"],"2026-12-24","private_pending_review"))
        add("fact_industrial_milestone",(key,event.isoformat(),event.year,r["status"],nonnegative_int(r["capacity_value"]),r["capacity_unit"],r["capacity_status"],source,r["capacity_source_url"],r["note"],i))
    for r in f.csv("audit/morocco_report_partner_totals.csv"):
        add("audit_report_partition_total",(int(r["year"]),r["flow"],r["report_product_group"],nonnegative_int(r["published_total_million_mad"]),r["source_table"]))
    return t
