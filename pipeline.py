from pathlib import Path
import sqlite3
import pandas as pd

RAW_FILE = "orders_raw.csv"
STORES_FILE = "dark_stores.csv"
CLEAN_FILE = "orders_clean.csv"
DB_FILE = "qc.db"


def _norm_city(val: object) -> str:
    s = str(val).strip().lower()
    if s in {"bangalore", "bengaluru"}:
        return "Bengaluru"
    if s == "mumbai":
        return "Mumbai"
    return str(val).strip()


def clean(raw: pd.DataFrame, stores: pd.DataFrame | None = None) -> pd.DataFrame:
    df = raw.copy()
    df["order_ts"] = pd.to_datetime(df["order_ts"], errors="coerce")
    df["delivery_minutes"] = pd.to_numeric(df["delivery_minutes"], errors="coerce")
    df = df.drop_duplicates(subset=["order_id"]) if "order_id" in df.columns else df.drop_duplicates()
    df = df.dropna(subset=["order_ts", "status", "delivery_minutes"])
    df = df[df["delivery_minutes"] >= 0].copy()

    if "city" in df.columns:
        df["city"] = df["city"].map(_norm_city)
        df = df[df["city"].isin(["Bengaluru", "Mumbai"])].copy()

    if stores is not None and not stores.empty and "store_id" in df.columns and "store_id" in stores.columns:
        s_df = stores[["store_id", "cluster"]].drop_duplicates(subset=["store_id"])
        df = df.merge(s_df, on="store_id", how="left")
    return df


def check(raw: pd.DataFrame, clean_df: pd.DataFrame) -> dict:
    raw_delivered = int((raw["status"] == "delivered").sum()) if "status" in raw.columns else 0
    clean_delivered = int((clean_df["status"] == "delivered").sum()) if "status" in clean_df.columns else 0
    reconciliation = {
        "raw_rows": int(len(raw)),
        "clean_rows": int(len(clean_df)),
        "dropped_rows": int(len(raw) - len(clean_df)),
        "raw_delivered": raw_delivered,
        "clean_delivered": clean_delivered,
    }
    print("=== RECONCILIATION (A1) ===")
    for k, v in reconciliation.items():
        print(f"{k}: {v}")
    return reconciliation


def summarize(clean_df: pd.DataFrame) -> dict:
    delivered = clean_df[clean_df["status"] == "delivered"].copy()
    delivered["on_time"] = delivered["delivery_minutes"] <= 10.0

    overall_pct = round(100.0 * float(delivered["on_time"].mean()), 2) if len(delivered) else 0.0
    by_city = (
        delivered.groupby("city", as_index=False)
        .agg(
            delivered_orders=("delivery_minutes", "count"),
            on_time_orders=("on_time", "sum"),
            sla_pct=("on_time", lambda s: round(100.0 * float(s.mean()), 2)),
        )
        .sort_values("city")
    )
    print("\n=== OVERALL COMPLIANCE (A3) ===")
    print(f"delivered_orders: {len(delivered)} | sla_pct: {overall_pct}%")

    print("\n=== COMPLIANCE BY CITY (A3) ===")
    print(by_city.to_string(index=False))

    print("\n=== WORST CLUSTER ===")
    if "cluster" in delivered.columns and delivered["cluster"].notna().any():
        by_cluster = (
            delivered.groupby(["city", "cluster"], as_index=False)
            .agg(
                orders=("delivery_minutes", "count"),
                late_orders=("on_time", lambda s: int((~s).sum())),
                compliance_pct=("on_time", lambda s: round(100.0 * float(s.mean()), 2)),
            )
        )
        by_cluster["late_rate"] = by_cluster["late_orders"] / by_cluster["orders"]
        worst_cluster = by_cluster.sort_values(["late_rate", "city", "cluster"], ascending=[False, True, True]).iloc[0]
        print(
            f"{worst_cluster['city']} - {worst_cluster['cluster']}: "
            f"orders={int(worst_cluster['orders'])}, late_orders={int(worst_cluster['late_orders'])}, "
            f"compliance_pct={worst_cluster['compliance_pct']}%"
        )
    else:
        print("cluster column not present in cleaned orders; check dark_stores.csv join keys.")
    worst_dict = worst_cluster.to_dict() if "worst_cluster" in locals() else None
    return {
        "overall_pct": overall_pct,
        "by_city": by_city,
        "worst_cluster": worst_dict,
    }


def main() -> None:
    base = Path("/content") if Path("/content").exists() else Path(".")
    raw_path = base / RAW_FILE
    stores_path = base / STORES_FILE

    raw = pd.read_csv(raw_path)
    stores = pd.read_csv(stores_path) if stores_path.exists() else None
    cleaned = clean(raw, stores)
    cleaned.to_csv(base / CLEAN_FILE, index=False)

    db_path = base / DB_FILE
    con = sqlite3.connect(db_path)
    try:
        cleaned.to_sql("orders_clean", con, if_exists="replace", index=False)
    finally:
        con.close()

    check(raw, cleaned)
    summarize(cleaned)


if __name__ == "__main__":
    main()

def run_sql_checks(db_path: Path = Path("/content/qc.db"), sql_root: Path = Path("/content/sql")) -> None:
    """Run any .sql files in sql_root against qc.db and verify SQL-vs-pandas parity."""
    if not db_path.exists():
        print(f"Skipping SQL checks: {db_path} not found.")
        return

    con = sqlite3.connect(db_path)
    try:
        orders = pd.read_sql_query("SELECT * FROM orders_clean", con)
        if sql_root.exists():
            for sql_file in sorted(sql_root.glob("*.sql")):
                query = sql_file.read_text(encoding="utf-8")
                df = pd.read_sql_query(query, con)
                print(f"\n=== SQL: {sql_file.name} ===")
                print(df.to_string(index=False))

        delivered = orders[orders["status"] == "delivered"].copy()
        if not delivered.empty:
            on_time = delivered["delivery_minutes"] <= 10.0
            pd_overall_pct = round(100.0 * float(on_time.mean()), 2)
            overall_sql = pd.read_sql_query(
                """
                SELECT
                    COUNT(*) AS delivered_orders,
                    SUM(CASE WHEN delivery_minutes <= 10.0 THEN 1 ELSE 0 END) AS on_time_orders,
                    ROUND(100.0 * AVG(CASE WHEN delivery_minutes <= 10.0 THEN 1.0 ELSE 0.0 END), 2) AS sla_pct
                FROM orders_clean
                WHERE status = 'delivered'
                """,
                con,
            )
            sql_overall_pct = float(overall_sql.loc[0, "sla_pct"])
            print(f"\nParity check -> pandas={pd_overall_pct}% | sql={sql_overall_pct}%")
            assert pd_overall_pct == sql_overall_pct, "Overall SLA mismatch between pandas and SQL"
    finally:
        con.close()


if __name__ == "__main__":
    run_sql_checks()
