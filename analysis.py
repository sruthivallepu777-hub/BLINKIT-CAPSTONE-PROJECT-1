import sqlite3
from pathlib import Path
import pandas as pd

try:
    BASE_DIR = Path(__file__).resolve().parent
except NameError:
    BASE_DIR = Path("/content") if Path("/content").exists() else Path.cwd()

DB_PATH = BASE_DIR / "qc.db"
CSV_PATH = BASE_DIR / "orders_clean.csv"
SQL_DIR = BASE_DIR / "sql"

EXPECTED_CITIES = {"Bengaluru", "Mumbai"}


def main() -> None:
    if DB_PATH.exists():
        con = sqlite3.connect(DB_PATH)
        try:
            df = pd.read_sql_query("SELECT * FROM orders_clean", con)
            overall_path = SQL_DIR / "compliance_overall.sql"
            city_path = SQL_DIR / "compliance_by_city.sql"
            sql_overall = (
                pd.read_sql_query(overall_path.read_text(encoding="utf-8"), con)
                if overall_path.exists()
                else None
            )
            sql_city = (
                pd.read_sql_query(city_path.read_text(encoding="utf-8"), con)
                if city_path.exists()
                else None
            )
        finally:
            con.close()
    else:
        df = pd.read_csv(CSV_PATH)
        sql_overall = None
        sql_city = None

    delivered = df[df["status"] == "delivered"].copy()
    delivered["delivery_minutes"] = pd.to_numeric(delivered["delivery_minutes"], errors="coerce")

    actual_cities = set(delivered["city"].dropna().unique())
    assert actual_cities == EXPECTED_CITIES, (
        f"Unnormalized city values detected: {sorted(actual_cities)}. "
        "Re-run /content/clean.py to reconcile city from dark_stores.csv."
    )

    on_time = delivered["delivery_minutes"] <= 10.0

    pd_overall = pd.DataFrame(
        [
            {
                "delivered_orders": int(len(delivered)),
                "on_time_orders": int(on_time.sum()),
                "sla_pct": round(100.0 * float(on_time.mean()), 2),
                "avg_delivery_minutes": round(float(delivered["delivery_minutes"].mean()), 2),
            }
        ]
    )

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
    pd_city = pd_city[
        [
            "city",
            "delivered_orders",
            "on_time_orders",
            "sla_pct",
            "vs_90_target_pp",
            "avg_delivery_minutes",
        ]
    ]

    print("=== PANDAS OVERALL ===")
    print(pd_overall.to_string(index=False))
    print("
=== PANDAS BY CITY ===")
    print(pd_city.to_string(index=False))

    if sql_overall is not None:
        overall_match = sql_overall.equals(pd_overall)
        print("
SQL vs pandas overall agree:", overall_match)
        assert overall_match, "Mismatch between SQL and pandas overall outputs"

    if sql_city is not None:
        cols = [
            "city",
            "delivered_orders",
            "on_time_orders",
            "sla_pct",
            "vs_90_target_pp",
            "avg_delivery_minutes",
        ]
        city_match = sql_city[cols].reset_index(drop=True).equals(pd_city)
        print("SQL vs pandas by-city agree:", city_match)
        assert city_match, "Mismatch between SQL and pandas by-city outputs"


if __name__ == "__main__":
    main()
