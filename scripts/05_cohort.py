"""Step 5: Customer cohort retention analysis.

Tracks whether customers who first bought in a given month come back in later
months - the classic retention matrix retail/saas teams use. A strong addition
to an analytics portfolio because it shows SQL window functions + pivoting.

Saves:
    output/sql_results/cohort_sizes.csv      - customers per cohort month
    output/sql_results/cohort_retention.csv  - retention % by cohort x month offset
"""
import sqlite3
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "sql_results"
OUT.mkdir(parents=True, exist_ok=True)

con = sqlite3.connect(ROOT / "output" / "analytics.db")

# Cohort = calendar month of the customer's FIRST purchase (window function),
# then one row per (customer, purchase month) with its cohort and month offset.
activity = pd.read_sql_query(
    """
    WITH first_orders AS (
        SELECT CustomerID, MIN(Transaction_Date) AS First_Order_Date
        FROM fact_orders
        GROUP BY CustomerID
    )
    SELECT o.CustomerID,
           strftime('%Y-%m', f.First_Order_Date)            AS Cohort_Month,
           strftime('%Y-%m', o.Transaction_Date)            AS Purchase_Month,
           (CAST(strftime('%Y', o.Transaction_Date) AS INT) - CAST(strftime('%Y', f.First_Order_Date) AS INT)) * 12
           + (CAST(strftime('%m', o.Transaction_Date) AS INT) - CAST(strftime('%m', f.First_Order_Date) AS INT)) AS Month_Offset
    FROM (SELECT CustomerID, Transaction_Date FROM fact_orders GROUP BY CustomerID, Transaction_Date) o
    JOIN first_orders f USING (CustomerID)
    """,
    con,
)

# how many customers are in each cohort (denominator)
cohort_sizes = (
    activity.groupby("Cohort_Month")["CustomerID"].nunique()
    .rename("Customers")
    .reset_index()
    .sort_values("Cohort_Month")
)

# numerator: distinct customers per (cohort, offset)
active = (
    activity.groupby(["Cohort_Month", "Month_Offset"])["CustomerID"]
    .nunique()
    .reset_index()
)

# retention matrix: percentage of the cohort that is still buying at each offset
pivot = active.pivot(index="Cohort_Month", columns="Month_Offset", values="CustomerID")
pivot = pivot.reindex(index=cohort_sizes.Cohort_Month, columns=range(0, 12))
retention = pivot.div(cohort_sizes.set_index("Cohort_Month").Customers, axis=0) * 100
retention = retention.round(1)

cohort_sizes.to_csv(OUT / "cohort_sizes.csv", index=False)
retention.to_csv(OUT / "cohort_retention.csv")

print("=== COHORT SIZES (customers acquired per month) ===")
print(cohort_sizes.to_string(index=False))
print("\n=== RETENTION MATRIX (% of cohort still buying at month offset) ===")
print(retention.to_string())
print(f"\nAverage M+1 retention: {retention[1].mean():.1f}%  |  Average M+6 retention: {retention[6].mean():.1f}%")
con.close()