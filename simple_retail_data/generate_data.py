from pathlib import Path
import numpy as np
import pandas as pd


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    rng = np.random.default_rng(42)
    n = 800

    dates = pd.to_datetime("2025-01-01") + pd.to_timedelta(
        rng.integers(0, 710, size=n), unit="D"
    )
    regions = rng.choice(
        ["North", "South", "East", "West"], size=n, p=[0.28, 0.30, 0.20, 0.22]
    )
    segments = rng.choice(
        ["Consumer", "Small Business", "Enterprise"], size=n, p=[0.55, 0.28, 0.17]
    )

    catalog = [
        ("Electronics", "Wireless Headphones", "AudioTech Ltd", 4500, 0.28),
        ("Electronics", "Smartwatch Pro", "PulseWear Inc", 12000, 0.30),
        ("Electronics", "Bluetooth Speaker", "AudioTech Ltd", 3200, 0.26),
        ("Computers", "Ultrabook Laptop 14-inch", "NovaPC Corp", 62000, 0.18),
        ("Computers", "27-inch 4K Monitor", "VisionDisplay Co", 24000, 0.22),
        ("Computers", "Mechanical Keyboard", "NovaPC Corp", 5500, 0.32),
        ("Home Appliances", "Air Purifier HEPA", "PureAir Systems", 14500, 0.25),
        ("Home Appliances", "Robot Vacuum", "SmartHome Labs", 22000, 0.24),
        ("Home Appliances", "Espresso Maker", "SmartHome Labs", 16000, 0.27),
        ("Accessories", "USB-C Fast Charger", "VoltEdge Gear", 1200, 0.38),
        ("Accessories", "Laptop Backpack", "VoltEdge Gear", 2400, 0.35),
        ("Accessories", "Ergonomic Mouse", "VisionDisplay Co", 2800, 0.34),
    ]

    idx = rng.integers(0, len(catalog), size=n)
    categories = [catalog[i][0] for i in idx]
    products = [catalog[i][1] for i in idx]
    suppliers = [catalog[i][2] for i in idx]
    base_prices = np.array([catalog[i][3] for i in idx], dtype=float)
    base_margins = np.array([catalog[i][4] for i in idx], dtype=float)

    qty = rng.integers(1, 8, size=n)
    unit_price = np.round(base_prices * rng.uniform(0.95, 1.06, size=n), 2)
    discount_pct = rng.choice(
        [0, 5, 10, 15, 20], size=n, p=[0.40, 0.25, 0.20, 0.10, 0.05]
    )
    revenue = np.round(qty * unit_price * (1 - discount_pct / 100.0), 2)
    cost = np.round(
        qty * base_prices * (1 - base_margins) * rng.uniform(0.96, 1.05, size=n), 2
    )
    profit = np.round(revenue - cost, 2)
    delivery_days = np.clip(
        rng.normal(loc=4.2, scale=1.8, size=n).round().astype(int), 1, 14
    )
    rating = np.clip(np.round(rng.normal(loc=4.3, scale=0.55, size=n), 1), 1.5, 5.0)
    order_status = rng.choice(
        ["Delivered", "In Transit", "Returned"], size=n, p=[0.89, 0.06, 0.05]
    )

    df = (
        pd.DataFrame(
            {
                "Order_ID": [f"ORD-{1001 + i}" for i in range(n)],
                "Order_Date": dates.strftime("%Y-%m-%d"),
                "Region": regions,
                "Customer_Segment": segments,
                "Category": categories,
                "Product": products,
                "Supplier": suppliers,
                "Quantity": qty,
                "Unit_Price_INR": unit_price,
                "Discount_Pct": discount_pct,
                "Revenue_INR": revenue,
                "Profit_INR": profit,
                "Delivery_Days": delivery_days,
                "Customer_Rating": rating,
                "Order_Status": order_status,
            }
        )
        .sort_values("Order_Date")
        .reset_index(drop=True)
    )
    df["Order_ID"] = [f"ORD-{1001 + i}" for i in range(len(df))]

    out_path = out_dir / "retail_sales.csv"
    df.to_csv(out_path, index=False)
    print(f"Generated {out_path} with shape {df.shape}")
    print(df.head(5).to_string(index=False))


if __name__ == "__main__":
    main()
