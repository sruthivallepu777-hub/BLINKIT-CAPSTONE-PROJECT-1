import sqlite3
from pathlib import Path
import pandas as pd

DB_PATH = Path("/content/qc.db")
SQL_DIR = Path("/content/sql")

def main() -> None:
    con = sqlite3.connect(DB_PATH)
    try:
        df = pd.read_sql_query("SELECT * FROM orders_clean", con)
        sql_overall = pd.read_sql_query((SQL_DIR / "compliance_overall.sql").read_text(encoding="utf-8"), con)
        sql_city = pd.read_sql_query((SQL_DIR / "compliance_by_city.sql").read_text(encoding="utf-8"), con)
    finally:
        con.close()

    delivered = df[df["status"] == "delivered"].copy()
    on_time = delivered["delivery_minutes"] <= 10.0
    pd_overall = pd.DataFrame([{
        "delivered_orders": int(len(delivered)),
        "on_time_orders": int(on_time.sum()),
        "sla_pct": round(100.0 * float(on_time.mean()), 2),
        "avg_delivery_minutes": round(float(delivered["delivery_minutes"].mean()), 2),
    }])
    pd_city = (
        delivered.assign(on_time=on_time)
        .groupby("city", as_index=False)
        .agg(
            delivered_orders=("delivery_minutes", "count"),
            on_time_orders=("on_time", "sum"),
            sla_pct=("on_time", lambda s: round(100.0 * float(s.mean()), 2)),
            avg_delivery_minutes=("delivery_minutes", lambda s: round(float(s.mean()), 2)),
        )
        .sort_values("city")
        .reset_index(drop=True)
    )
    pd_city["on_time_orders"] = pd_city["on_time_orders"].astype(int)
    pd_city["vs_90_target_pp"] = (pd_city["sla_pct"] - 90.0).round(2)

    sql_city_cmp = sql_city[
        ["city", "delivered_orders", "on_time_orders", "sla_pct", "vs_90_target_pp", "avg_delivery_minutes"]
    ].reset_index(drop=True)
    pd_city_cmp = pd_city[
        ["city", "delivered_orders", "on_time_orders", "sla_pct", "vs_90_target_pp", "avg_delivery_minutes"]
    ]

    print("=== PANDAS OVERALL ===")
    print(pd_overall.to_string(index=False))
    print("SQL vs pandas overall agree:", sql_overall.equals(pd_overall))
    print("
=== PANDAS BY CITY ===")
    print(pd_city_cmp.to_string(index=False))
    print("SQL vs pandas by-city agree:", sql_city_cmp.equals(pd_city_cmp))

if __name__ == "__main__":
    main()
