from pathlib import Path
import pandas as pd

def clean_orders(base_dir: Path | None = None) -> pd.DataFrame:
    base = base_dir or Path(__file__).resolve().parent
    raw = pd.read_csv(base / "orders_raw.csv")
    stores = pd.read_csv(base / "dark_stores.csv")

    raw_rows = len(raw)
    after_dedup = raw.drop_duplicates().copy()
    duplicates_removed = raw_rows - len(after_dedup)

    test_mask = pd.Series(False, index=after_dedup.index)
    if "customer_id" in after_dedup.columns:
        test_mask |= after_dedup["customer_id"].astype(str).str.strip().str.lower().eq("test_01")
    if "city" in after_dedup.columns:
        test_mask |= after_dedup["city"].astype(str).str.strip().str.lower().eq("test")

    after_test = after_dedup[~test_mask].copy()
    test_records_removed = len(after_dedup) - len(after_test)

    store_cols = [c for c in ["store_id", "city", "cluster"] if c in stores.columns]
    stores_lookup = stores[store_cols].drop_duplicates(subset=["store_id"]).rename(columns={"city": "store_city"})
    cleaned = after_test.merge(stores_lookup, on="store_id", how="left")
    if "store_city" in cleaned.columns:
        cleaned["city"] = cleaned["store_city"].fillna(cleaned.get("city"))
        cleaned = cleaned.drop(columns=["store_city"])

    cleaned.to_csv(base / "orders_clean.csv", index=False)

    status = cleaned["status"].astype(str).str.strip().str.lower() if "status" in cleaned.columns else pd.Series([], dtype=str)
    print(f"raw_rows={raw_rows} duplicates_removed={duplicates_removed} test_records_removed={test_records_removed} clean_rows={len(cleaned)} cancelled={(status=='cancelled').sum()} delivered={(status=='delivered').sum()}")
    return cleaned

if __name__ == "__main__":
    clean_orders()
