"""Step 2: Business analysis run as SQL against the warehouse.

Every query is saved to output/sql_results/ as a CSV and printed to the console,
demonstrating end-to-end SQL -> insights workflow.
"""
import sqlite3
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "sql_results"
OUT.mkdir(parents=True, exist_ok=True)

QUERIES = {
    "kpi_snapshot": """
        SELECT COUNT(DISTINCT TransactionID)              AS Total_Orders,
               COUNT(DISTINCT CustomerID)                AS Total_Customers,
               ROUND(SUM(Revenue), 2)                    AS Total_Revenue,
               ROUND(SUM(Revenue)/COUNT(DISTINCT TransactionID), 2) AS Avg_Order_Value,
               ROUND(SUM(Quantity), 0)                   AS Units_Sold,
               ROUND(AVG(Quantity), 2)                   AS Units_Per_Order
        FROM fact_orders;""",

    "q1_monthly_trend": """
        SELECT Month_Name, Month,
               COUNT(DISTINCT TransactionID) AS Orders,
               ROUND(SUM(Revenue), 2)        AS Revenue,
               ROUND(SUM(Revenue)/COUNT(DISTINCT TransactionID), 2) AS AOV
        FROM fact_orders
        GROUP BY Month, Month_Name
        ORDER BY Month;""",

    "q2_category_performance": """
        SELECT Product_Category,
               ROUND(SUM(Revenue), 2)   AS Revenue,
               ROUND(100.0*SUM(Revenue)/SUM(SUM(Revenue)) OVER (), 1) AS Revenue_Share_pct,
               COUNT(DISTINCT TransactionID) AS Orders,
               ROUND(SUM(Revenue)/COUNT(DISTINCT TransactionID), 2) AS AOV
        FROM fact_orders
        GROUP BY Product_Category
        ORDER BY Revenue DESC;""",

    "q3_top_customers": """
        SELECT CustomerID,
               COUNT(DISTINCT TransactionID) AS Orders,
               ROUND(SUM(Revenue), 2)        AS Revenue,
               MAX(Transaction_Date)         AS Last_Order
        FROM fact_orders
        GROUP BY CustomerID
        ORDER BY Revenue DESC
        LIMIT 10;""",

    "q4_pareto_customers": """
        WITH cust AS (
            SELECT CustomerID, SUM(Revenue) AS Revenue
            FROM fact_orders GROUP BY CustomerID
        ),
        ranked AS (
            SELECT CustomerID, Revenue,
                   ROW_NUMBER() OVER (ORDER BY Revenue DESC)              AS rn,
                   COUNT(*) OVER ()                                       AS n,
                   SUM(Revenue) OVER (ORDER BY Revenue DESC)              AS cum,
                   SUM(Revenue) OVER ()                                   AS total
            FROM cust
        )
        SELECT 'Top 20% customers' AS Segment,
               SUM(CASE WHEN rn <= ROUND(0.2*n) THEN 1 ELSE 0 END)       AS Customers,
               ROUND(100.0*SUM(CASE WHEN rn <= ROUND(0.2*n) THEN Revenue ELSE 0 END)/MAX(total), 2) AS Revenue_Share_pct
        FROM ranked;""",

    "q5_coupon_effectiveness": """
        SELECT Product_Category,
               COUNT(*) AS Lines,
               ROUND(100.0*SUM(CASE WHEN Coupon_Status='Used' THEN 1 ELSE 0 END)/COUNT(*), 2) AS Used_pct,
               ROUND(100.0*SUM(CASE WHEN Coupon_Status='Clicked' THEN 1 ELSE 0 END)/COUNT(*), 2) AS Clicked_pct,
               ROUND(SUM(Revenue), 2) AS Revenue
        FROM fact_orders
        GROUP BY Product_Category
        ORDER BY Used_pct DESC;""",

    "q6_weekday_pattern": """
        SELECT Weekday,
               COUNT(DISTINCT TransactionID) AS Orders,
               ROUND(SUM(Revenue), 2) AS Revenue
        FROM fact_orders
        GROUP BY Weekday
        ORDER BY Revenue DESC;""",

    "q7_geo_gender": """
        SELECT d.Location, d.Gender,
               COUNT(DISTINCT o.TransactionID) AS Orders,
               ROUND(SUM(o.Revenue), 2)        AS Revenue,
               ROUND(AVG(d.Tenure_Months), 1)  AS Avg_Tenure
        FROM fact_orders o
        JOIN dim_customers d USING (CustomerID)
        GROUP BY d.Location, d.Gender
        ORDER BY Revenue DESC;""",

    "q8_marketing_roi": """
        WITH weekly AS (
            SELECT strftime('%Y-W%W', Transaction_Date) AS Week,
                   ROUND(SUM(Revenue), 2) AS Revenue
            FROM fact_orders GROUP BY Week
        ),
        spend AS (
            SELECT strftime('%Y-W%W', Date) AS Week,
                   ROUND(SUM(Online_Spend + Offline_Spend), 2) AS Marketing_Spend
            FROM dim_marketing GROUP BY Week
        )
        SELECT w.Week,
               w.Revenue,
               s.Marketing_Spend,
               ROUND(w.Revenue/NULLIF(s.Marketing_Spend, 0), 3) AS ROAS
        FROM weekly w JOIN spend s USING (Week)
        ORDER BY w.Week;""",
}


def run_all():
    con = sqlite3.connect(ROOT / "output" / "analytics.db")
    for name, sql in QUERIES.items():
        df = pd.read_sql_query(sql, con)
        df.to_csv(OUT / f"{name}.csv", index=False)
        print(f"\n{'='*70}\n{name}\n{'='*70}")
        print(df.to_string(index=False, max_rows=20))
    con.close()
    print(f"\nAll results saved -> {OUT}")


if __name__ == "__main__":
    run_all()