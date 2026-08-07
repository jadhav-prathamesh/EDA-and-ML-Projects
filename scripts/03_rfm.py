"""Step 3: RFM segmentation (Recency, Frequency, Monetary).

Groups customers into business segments so marketing can target each group
differently. Saves: output/sql_results/rfm_customers.csv (per customer)
and output/sql_results/rfm_segments.csv (segment summaries).
"""
import pandas as pd
import numpy as np
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "sql_results"

con = sqlite3.connect(ROOT / "output" / "analytics.db")

rfm = pd.read_sql_query(
    """
    SELECT o.CustomerID,
           julianday(DATE('2019-12-31')) - julianday(MAX(o.Transaction_Date)) AS Recency_Days,
           COUNT(DISTINCT o.TransactionID)                                     AS Frequency,
           ROUND(SUM(o.Revenue), 2)                                            AS Monetary
    FROM fact_orders o
    GROUP BY o.CustomerID;
    """,
    con,
)

# 1-4 quartile scores, 4 = best.
# Recency: fewest days since last order = best  -> invert labels.
# Frequency / Monetary: higher raw value = best -> keep ascending labels.
rfm["R_Score"] = pd.qcut(rfm.Recency_Days.rank(method="first"), 4, labels=[4, 3, 2, 1]).astype(int)
rfm["F_Score"] = pd.qcut(rfm.Frequency.rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
rfm["M_Score"] = pd.qcut(rfm.Monetary.rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
rfm["RFM_Score"] = rfm.R_Score * 100 + rfm.F_Score * 10 + rfm.M_Score


def segment_name(row):
    r, f, m = row.R_Score, row.F_Score, row.M_Score
    if r >= 4 and f >= 4 and m >= 3:
        return "Champions"
    if r >= 3 and f >= 3:
        return "Loyal Customers"
    if r <= 2 and f >= 3 and m >= 3:
        return "Cant Lose Them"
    if r >= 3 and m >= 3:
        return "Potential Loyalists"
    if r >= 3:
        return "New Customers"
    if m >= 3:
        return "Hibernating High-Value"
    return "At-Risk / Low-Value"


rfm["Segment"] = rfm.apply(segment_name, axis=1)

order = ["Champions", "Loyal Customers", "Cant Lose Them", "Potential Loyalists",
         "New Customers", "Hibernating High-Value", "At-Risk / Low-Value"]
rfm["Segment"] = pd.Categorical(rfm["Segment"], categories=order, ordered=True)

seg = rfm.groupby("Segment", observed=True).agg(
    Customers=("CustomerID", "count"),
    Avg_Recency_Days=("Recency_Days", "mean"),
    Avg_Frequency=("Frequency", "mean"),
    Avg_Spend=("Monetary", "mean"),
    Total_Revenue=("Monetary", "sum"),
).round(2)
seg["Share_of_Customers_pct"] = (100 * seg.Customers / seg.Customers.sum()).round(1)
seg["Share_of_Revenue_pct"] = (100 * seg.Total_Revenue / seg.Total_Revenue.sum()).round(1)
seg = seg.sort_values("Total_Revenue", ascending=False)

rfm.to_csv(OUT / "rfm_customers.csv", index=False)
seg.to_csv(OUT / "rfm_segments.csv")

print("=== RFM SEGMENT SUMMARY ===")
print(seg.to_string())
print(f"\nTotal revenue covered: ${rfm.Monetary.sum():,.2f} across {rfm.CustomerID.nunique()} customers")

con.close()