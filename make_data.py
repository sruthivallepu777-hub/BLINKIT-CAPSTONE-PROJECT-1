from pathlib import Path
import sys

def main() -> None:
    base = Path(__file__).resolve().parent
    required = [base / "orders_raw.csv", base / "dark_stores.csv"]
    missing = [p.name for p in required if not p.exists()]
    if missing:
        print(f"Missing input files: {', '.join(missing)}", file=sys.stderr)
        sys.exit(1)
    print("Input datasets present: orders_raw.csv, dark_stores.csv")

if __name__ == "__main__":
    main()
