from pathlib import Path
import sqlite3
import pandas as pd

RAW_FILE = "orders_raw.csv"
STORES_FILE = "dark_stores.csv"
CLEAN_FILE = "orders_clean.csv"
DB_FILE = "qc.db"


def _resolve_base_dir() -> Path:
    try:
        script_dir = Path(__file__).resolve().parent
        if (script_dir / RAW_FILE).exists():
            return script_dir
    except NameError:
        pass

    content_dir = Path("/content")
    if (content_dir / RAW_FILE).exists():
        return content_dir
    return Path.cwd()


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
    if "order_id" in df.columns:
        df = df[~df["order_id"].astype(str).str.startswith("QCT", na=False)].copy()
    if "customer_id" in df.columns:
        df = df[df["customer_id"] != "test_01"].copy()

    df = df.dropna(subset=["order_ts", "status"])
    valid_mins = df["delivery_minutes"].isna() | (df["delivery_minutes"] >= 0)
    df = df[valid_mins].copy()

    if "city" in df.columns:
        df["city"] = df["city"].map(_norm_city)
        df = df[df["city"].isin(["Bengaluru", "Mumbai"])].copy()

    if stores is not None and not stores.empty and {"store_id", "cluster"}.issubset(stores.columns):
        s_df = stores[["store_id", "cluster"]].drop_duplicates(subset=["store_id"])
        df = df.drop(columns=["cluster"], errors="ignore").merge(s_df, on="store_id", how="left")
    return df


def check(raw: pd.DataFrame, clean_df: pd.DataFrame) -> dict:
    reconciliation = {
        "raw_rows": int(len(raw)),
        "clean_rows": int(len(clean_df)),
        "dropped_rows": int(len(raw) - len(clean_df)),
        "cancelled": int((clean_df["status"] == "cancelled").sum()) if "status" in clean_df.columns else 0,
        "delivered": int((clean_df["status"] == "delivered").sum()) if "status" in clean_df.columns else 0,
    }
    print("=== RECONCILIATION (A1) ===")
    for k, v in reconciliation.items():
        print(f"{k}: {v}")
    return reconciliation


def summarize(clean_df: pd.DataFrame) -> dict:
    delivered = clean_df[(clean_df["status"] == "delivered") & clean_df["delivery_minutes"].notna()].copy()
    if delivered.empty:
        print("\n=== OVERALL COMPLIANCE (A3) ===\nNo delivered rows with delivery_minutes.")
        return {"overall_pct": 0.0, "by_city": pd.DataFrame(), "worst_cluster": None}

    delivered["on_time"] = delivered["delivery_minutes"] <= 10.0
    overall_pct = round(100.0 * float(delivered["on_time"].mean()), 2)

    by_city = (
        delivered.groupby("city", as_index=False)
        .agg(
            delivered_orders=("delivery_minutes", "count"),
            on_time_orders=("on_time", "sum"),
            sla_pct=("on_time", lambda s: round(100.0 * float(s.mean()), 2)),
        )
        .sort_values("city")
    )
    print(f"\n=== OVERALL COMPLIANCE (A3) ===\ndelivered_orders: {len(delivered)} | sla_pct: {overall_pct}%")
    print("\n=== COMPLIANCE BY CITY (A3) ===")
    print(by_city.to_string(index=False))

    worst_dict = None
    if "cluster" in delivered.columns and delivered["cluster"].notna().any():
        by_cluster = delivered.groupby(["city", "cluster"], as_index=False).agg(
            orders=("delivery_minutes", "count"),
            late_orders=("on_time", lambda s: int((~s).sum())),
            compliance_pct=("on_time", lambda s: round(100.0 * float(s.mean()), 2)),
        )
        by_cluster["late_rate"] = by_cluster["late_orders"] / by_cluster["orders"]
        worst = by_cluster.sort_values(["late_rate", "city", "cluster"], ascending=[False, True, True]).iloc[0]
        worst_dict = worst.to_dict()
        print(
            f"\n=== WORST CLUSTER ===\n{worst['city']} - {worst['cluster']}: "
            f"orders={int(worst['orders'])}, late_orders={int(worst['late_orders'])}, "
            f"compliance_pct={worst['compliance_pct']}%"
        )
    return {"overall_pct": overall_pct, "by_city": by_city, "worst_cluster": worst_dict}


def run_sql_checks(db_path: Path, sql_root: Path, expected_overall_pct: float) -> None:
    if not db_path.exists():
        print(f"Skipping SQL checks: {db_path} not found.")
        return

    con = sqlite3.connect(db_path)
    try:
        if sql_root.exists():
            for sql_file in sorted(sql_root.glob("*.sql")):
                df = pd.read_sql_query(sql_file.read_text(encoding="utf-8"), con)
                print(f"\n=== SQL: {sql_file.name} ===")
                print(df.to_string(index=False))

        overall_sql = pd.read_sql_query(
            """
            SELECT ROUND(100.0 * AVG(CASE WHEN delivery_minutes <= 10.0 THEN 1.0 ELSE 0.0 END), 2) AS sla_pct
            FROM orders_clean
            WHERE status = 'delivered'
            """,
            con,
        )
        sql_overall_pct = float(overall_sql.loc[0, "sla_pct"])
        print(f"\nParity check -> pandas={expected_overall_pct}% | sql={sql_overall_pct}%")
        assert abs(expected_overall_pct - sql_overall_pct) <= 0.02, "Overall SLA mismatch"
    finally:
        con.close()


def main() -> None:
    base = _resolve_base_dir()
    raw = pd.read_csv(base / RAW_FILE)
    stores_path = base / STORES_FILE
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
    summary = summarize(cleaned)
    run_sql_checks(db_path, base / "sql", summary["overall_pct"])


if __name__ == "__main__":
    main()
