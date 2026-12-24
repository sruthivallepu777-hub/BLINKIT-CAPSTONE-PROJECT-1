import os
import sqlite3
from pathlib import Path
import pandas as pd

BASE_DIR = Path(os.environ.get("BLINKIT_DATA_DIR", "/content" if Path("/content").exists() else "."))
RAW_CSV = BASE_DIR / "orders_raw.csv"
STORES_CSV = BASE_DIR / "dark_stores.csv"
CLEAN_CSV = BASE_DIR / "orders_clean.csv"
DB_PATH = BASE_DIR / "qc.db"


def main() -> None:
    raw_df = pd.read_csv(RAW_CSV)
    raw_rows = len(raw_df)

    # 1. Remove exact duplicate rows
    dedup_df = raw_df.drop_duplicates().copy()
    duplicates_removed = raw_rows - len(dedup_df)

    # 2. Remove test records (customer_id == 'test_01' or QCT prefix)
    is_test = pd.Series(False, index=dedup_df.index)
    if "customer_id" in dedup_df.columns:
        is_test = is_test | (dedup_df["customer_id"].astype(str).str.strip() == "test_01")
    if "order_id" in dedup_df.columns:
        is_test = is_test | (
            dedup_df["order_id"].astype(str).str.strip().str.startswith("QCT", na=False)
        )
    filtered_df = dedup_df[~is_test].copy()
    test_records_removed = len(dedup_df) - len(filtered_df)

    # 3. Validate timestamps and delivered delivery_minutes while preserving cancelled rows
    filtered_df["order_ts"] = pd.to_datetime(filtered_df["order_ts"], errors="coerce")
    filtered_df["delivery_minutes"] = pd.to_numeric(filtered_df["delivery_minutes"], errors="coerce")
    filtered_df = filtered_df.dropna(subset=["order_ts", "status"]).copy()

    delivered_mask = filtered_df["status"] == "delivered"
    invalid_delivered = delivered_mask & (
        filtered_df["delivery_minutes"].isna() | (filtered_df["delivery_minutes"] < 0)
    )
    if invalid_delivered.any():
        raise ValueError(f"Found {int(invalid_delivered.sum())} invalid delivered delivery_minutes rows.")

    # 4. Replace city with dark_stores.csv city via merge on store_id, and bring in cluster
    store_cols = [c for c in ["store_id", "city", "cluster"] if c in pd.read_csv(STORES_CSV, nrows=1).columns]
    stores_df = pd.read_csv(STORES_CSV)[store_cols].drop_duplicates(subset=["store_id"])
    merged_df = filtered_df.drop(columns=["city"], errors="ignore").merge(
        stores_df, on="store_id", how="left"
    )

    if "city" in merged_df.columns:
        unmatched_city = int(merged_df["city"].isna().sum())
        assert unmatched_city == 0, f"Unmatched store_id in city merge: {unmatched_city}"
    if "cluster" in merged_df.columns:
        unmatched_cluster = int(merged_df["cluster"].isna().sum())
        assert unmatched_cluster == 0, f"Unmatched store_id in cluster merge: {unmatched_cluster}"

    # Format order_ts consistently for SQLite STRFTIME('%W', ...) and STRFTIME('%H', ...)
    merged_df["order_ts"] = merged_df["order_ts"].dt.strftime("%Y-%m-%d %H:%M:%S")

    ordered_cols = [
        "order_id",
        "customer_id",
        "store_id",
        "city",
        "cluster",
        "order_ts",
        "category",
        "items",
        "order_value_inr",
        "distance_km",
        "delivery_minutes",
        "status",
    ]
    extra_cols = [c for c in merged_df.columns if c not in ordered_cols]
    clean_df = merged_df[[c for c in ordered_cols if c in merged_df.columns] + extra_cols]
    clean_df.to_csv(CLEAN_CSV, index=False)

    reconciliation = pd.DataFrame(
        [
            {
                "raw_rows": raw_rows,
                "duplicates_removed": duplicates_removed,
                "test_records_removed": test_records_removed,
                "clean_rows": len(clean_df),
                "cancelled": int((clean_df["status"] == "cancelled").sum()),
                "delivered": int((clean_df["status"] == "delivered").sum()),
            }
        ]
    )
    print(reconciliation.to_string(index=False))

    con = sqlite3.connect(DB_PATH)
    try:
        clean_df.to_sql("orders_clean", con, if_exists="replace", index=False)
        stores_df.to_sql("dark_stores", con, if_exists="replace", index=False)
        con.execute("CREATE INDEX IF NOT EXISTS idx_orders_clean_status ON orders_clean(status)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_orders_clean_store ON orders_clean(store_id)")
        con.commit()
    finally:
        con.close()


if __name__ == "__main__":
    main()
