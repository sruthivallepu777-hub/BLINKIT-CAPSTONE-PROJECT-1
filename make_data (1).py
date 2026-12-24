import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path

try:
    BASE_DIR = Path(__file__).resolve().parent
except NameError:
    BASE_DIR = Path("/content") if Path("/content").exists() else Path.cwd()

STORES = [
    (f"S{2 * i + k + 1:02d}", city, cl)
    for i, (city, cl) in enumerate([
        ("Mumbai", "Andheri West"),
        ("Mumbai", "Powai"),
        ("Mumbai", "Bandra"),
        ("Mumbai", "Lower Parel"),
        ("Bengaluru", "Koramangala"),
        ("Bengaluru", "HSR Layout"),
        ("Bengaluru", "Indiranagar"),
        ("Bengaluru", "Whitefield"),
    ])
    for k in (0, 1)
]

CATS = [
    "Grocery & Staples",
    "Fruits & Vegetables",
    "Dairy & Bakery",
    "Snacks & Beverages",
    "Ice Cream & Frozen",
    "Personal Care & Household",
]
HOURS = list(range(7, 24))
HOUR_W = [2, 4, 5, 4, 3, 4, 4, 3, 3, 3, 4, 6, 9, 10, 8, 5, 3]
SPELL = {
    "Mumbai": ["Mumbai", "mumbai", "Mumbai "],
    "Bengaluru": ["Bengaluru", "Bangalore", "bengaluru"],
}


def main() -> None:
    rng = random.Random(2608)
    u = rng.random

    def gauss() -> float:
        return math.sqrt(-2 * math.log(1 - u())) * math.cos(2 * math.pi * u())

    def pick(items, weights):
        t, acc = u() * sum(weights), 0.0
        for it, w in zip(items, weights):
            acc += w
            if t < acc:
                return it
        return items[-1]

    stores_path = BASE_DIR / "dark_stores.csv"
    with open(stores_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["store_id", "city", "cluster"])
        w.writerows(STORES)

    rows, n_id = [], 100000
    for d in range(28):
        day = date(2026, 11, 2) + timedelta(days=d)
        week = d // 7 + 1
        hw = [x * (1 + 0.12 * (week - 1)) if 19 <= h <= 21 else x for h, x in zip(HOURS, HOUR_W)]
        for _ in range(int(700 * (1.15 if day.weekday() >= 5 else 1.0))):
            n_id += 1
            sid, city, cluster = STORES[int(u() * 16)]
            hour = pick(HOURS, hw)
            cw = [30, 18, 16, 18, 8, 10]
            if hour >= 20:
                cw[4] *= 3
            if hour <= 10:
                cw[1] *= 2
            cat = pick(CATS, cw)
            ts = f"{day.isoformat()} {hour:02d}:{int(u() * 60):02d}:{int(u() * 60):02d}"
            dist = 0.8 + 1.7 * u() if cluster == "Whitefield" else 0.3 + 1.5 * u() ** 1.4
            prep = 3.0 * math.exp(0.45 * gauss())
            if 19 <= hour <= 21:
                prep *= 1 + (0.45 + 0.08 * (week - 1)) * (1.2 if city == "Mumbai" else 1.0)
            if city == "Mumbai" and cat == "Fruits & Vegetables":
                prep += 1.5
            mins = round(prep + max(0.8, 2.3 * dist + 0.8 * gauss()) + 1.0, 1)
            cancelled = u() < 0.03
            items = 1 + int(u() * 10)
            value = int(round(120 * math.exp(0.5 * gauss()) * (1 + 0.35 * items) / 5) * 5)
            rows.append([
                f"QC{n_id}",
                f"C{1000 + int(u() * 6000)}",
                sid,
                SPELL[city][int(u() * 3)],
                ts,
                cat,
                items,
                value,
                round(dist, 2),
                "" if cancelled else mins,
                "cancelled" if cancelled else "delivered",
            ])

    dups = [list(rows[int(u() * len(rows))]) for _ in range(240)]
    tests = [
        [
            f"QCT{i + 1:03d}",
            "test_01",
            "S01",
            "test",
            f"2026-11-{10 + i % 10:02d} 11:{i:02d}:00",
            "Grocery & Staples",
            1,
            100,
            0.5,
            1.0,
            "delivered",
        ]
        for i in range(30)
    ]
    allrows = rows + dups + tests
    for i in range(len(allrows) - 1, 0, -1):
        j = int(u() * (i + 1))
        allrows[i], allrows[j] = allrows[j], allrows[i]

    raw_path = BASE_DIR / "orders_raw.csv"
    with open(raw_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "order_id",
            "customer_id",
            "store_id",
            "city",
            "order_ts",
            "category",
            "items",
            "order_value_inr",
            "distance_km",
            "delivery_minutes",
            "status",
        ])
        w.writerows(allrows)
    print(f"{len(allrows)} rows written to {raw_path}")


if __name__ == "__main__":
    main()
