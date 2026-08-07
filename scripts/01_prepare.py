"""Step 1: Clean, standardize and load all raw sources into a SQLite data warehouse.

Outputs:
    output/clean/*.csv        - cleaned tables (ready for Excel/Power BI)
    output/analytics.db       - SQLite warehouse with orders/dimensions
    output/dq_report.txt      - data quality summary
"""
import pandas as pd
import sqlite3
import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT, CLEAN = ROOT / "data", ROOT / "output", ROOT / "output" / "clean"
CLEAN.mkdir(parents=True, exist_ok=True)


def parse_date(s):
    return pd.to_datetime(s, format="%m/%d/%Y", errors="coerce")


def main():
    dq = []

    # ---------- 1. Fact table: online sales ----------
    sales = pd.read_csv(RAW / "Online_Sales.csv")
    n_raw = len(sales)
    sales["Transaction_Date"] = parse_date(sales["Transaction_Date"])
    dq.append(f"[online_sales] raw rows={n_raw}, bad dates={sales.Transaction_Date.isna().sum()}")

    # one-time delivery charge per transaction, not per line
    line = sales.groupby("Transaction_ID")["Delivery_Charges"].first().reset_index()
    sales = sales.merge(line, on="Transaction_ID", suffixes=("", "_txn"), how="left")
    sales["Shipping_Cost"] = sales["Delivery_Charges_txn"]

    # Revenue per line = product value + fair share of the single per-order shipping charge.
    # This keeps SUM(Revenue) == true order revenue (shipping counted once per transaction).
    # NOTE: per-line Revenue is NOT rounded, so the sum per order equals Order_Revenue exactly.
    lines_per_order = sales.groupby("Transaction_ID")["Product_SKU"].transform("count")
    sales["Line_Revenue"] = (sales["Quantity"] * sales["Avg_Price"]).round(2)
    sales["Revenue"] = sales["Line_Revenue"] + sales["Shipping_Cost"] / lines_per_order

    sales["Order_Line_Count"] = sales.groupby("Transaction_ID")["Product_SKU"].transform("nunique")
    sales["Order_Revenue"] = sales.groupby("Transaction_ID")["Line_Revenue"].transform("sum")
    sales["Order_Revenue"] = (sales["Order_Revenue"] + sales["Shipping_Cost"]).round(2)
    sales["Month"] = sales["Transaction_Date"].dt.month
    sales["Month_Name"] = sales["Transaction_Date"].dt.strftime("%b")
    sales["Quarter"] = sales["Transaction_Date"].dt.quarter
    sales["Weekday"] = sales["Transaction_Date"].dt.day_name()

    # ---------- 2. Dimensions ----------
    cust = pd.read_excel(RAW / "CustomersData.xlsx")
    cust["Gender"] = cust["Gender"].str.upper().map({"M": "Male", "F": "Female"})
    cust["Tenure_Bucket"] = pd.cut(
        cust["Tenure_Months"], bins=[0, 12, 24, 36, 72, 120],
        labels=["0-1y", "1-2y", "2-3y", "3-6y", "6y+"],
    )
    dq.append(f"[customers] {len(cust)} rows, {cust.CustomerID.nunique()} unique ids")

    tax = pd.read_excel(RAW / "Tax_amount.xlsx")
    tax = tax.rename(columns={"GST": "GST_Rate"})
    tax["GST_Rate"] = (tax["GST_Rate"] * 100).round(2)
    dq.append(f"[tax] {len(tax)} categories")

    cpn = pd.read_csv(RAW / "Discount_Coupon.csv")
    cpn["Discount_pct"] = cpn["Discount_pct"].astype(int)
    dq.append(f"[coupons] {len(cpn)} rows")

    mkt = pd.read_csv(RAW / "Marketing_Spend.csv")
    mkt["Date"] = parse_date(mkt["Date"])
    mkt["Month"] = mkt["Date"].dt.month
    mkt["Quarter"] = mkt["Date"].dt.quarter
    dq.append(f"[marketing] {len(mkt)} days, bad dates={mkt.Date.isna().sum()}")

    # ---------- 3. Write cleaned CSVs ----------
    sales.to_csv(CLEAN / "fact_orders.csv", index=False)
    cust.to_csv(CLEAN / "dim_customers.csv", index=False)
    tax.to_csv(CLEAN / "dim_tax_rates.csv", index=False)
    cpn.to_csv(CLEAN / "dim_coupons.csv", index=False)
    mkt.to_csv(CLEAN / "dim_marketing.csv", index=False)

    # ---------- 4. Build SQLite warehouse ----------
    db = OUT / "analytics.db"
    db.unlink(missing_ok=True)
    con = sqlite3.connect(db)
    sales = sales.rename(columns={"Transaction_ID": "TransactionID"})
    sales.to_sql("fact_orders", con, index=False, if_exists="replace")
    cust.to_sql("dim_customers", con, index=False, if_exists="replace")
    tax.to_sql("dim_tax_rates", con, index=False, if_exists="replace")
    cpn.to_sql("dim_coupons", con, index=False, if_exists="replace")
    mkt.to_sql("dim_marketing", con, index=False, if_exists="replace")
    con.execute("CREATE INDEX IF NOT EXISTS ix_orders_cust ON fact_orders(CustomerID)")
    con.execute("CREATE INDEX IF NOT EXISTS ix_orders_date ON fact_orders(Transaction_Date)")
    con.close()

    # ---------- 5. Data quality report ----------
    dq.append(
        f"[orders fact] {len(sales)} line items, {sales.TransactionID.nunique()} orders, "
        f"{sales.CustomerID.nunique()} customers"
    )
    dq.append(f"[orders fact] revenue range: {sales.Revenue.min():,.2f} - {sales.Revenue.max():,.2f}")
    dq.append(f"nulls remaining: {int(sales.isna().sum().sum())}")
    (OUT / "dq_report.txt").write_text("\n".join(dq))

    print("\n".join(dq))
    print(f"\nDB written -> {db}")


if __name__ == "__main__":
    main()
