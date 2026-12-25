"""Contract tests for the analytics pipeline.

Run with:  python -m pytest tests/ -v
Or:        python tests/test_pipeline.py
"""
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"


@pytest.fixture(scope="module")
def con():
    conn = sqlite3.connect(OUT / "analytics.db")
    yield conn
    conn.close()


@pytest.fixture(scope="module")
def multi_line_orders(con):
    # only orders with >1 line (where shipping allocation matters)
    return pd.read_sql_query(
        "SELECT * FROM fact_orders WHERE Order_Line_Count > 1", con
    )


def test_warehouse_tables_exist(con):
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    required = {"fact_orders", "dim_customers", "dim_tax_rates", "dim_coupons", "dim_marketing"}
    assert required.issubset(tables), f"missing tables: {required - tables}"


def test_no_null_keys(con):
    n = pd.read_sql_query(
        "SELECT COUNT(*) AS n FROM fact_orders WHERE CustomerID IS NULL OR TransactionID IS NULL", con
    ).iloc[0]["n"]
    assert n == 0


def test_revenue_non_negative(multi_line_orders):
    assert (multi_line_orders["Revenue"] >= 0).all()


def test_shipping_counted_once_per_order(multi_line_orders):
    # SUM(per-line Revenue) inside an order must equal that order's Order_Revenue
    per_line = multi_line_orders.groupby("TransactionID")["Revenue"].sum()
    per_order = multi_line_orders.groupby("TransactionID")["Order_Revenue"].first()
    assert (per_line - per_order).abs().max() < 0.01


def test_rfm_output_files_exist():
    customers = pd.read_csv(OUT / "sql_results" / "rfm_customers.csv")
    segments = pd.read_csv(OUT / "sql_results" / "rfm_segments.csv")
    assert {"CustomerID", "Segment", "RFM_Score"} <= set(customers.columns)
    assert "Total_Revenue" in segments.columns
    # every customer must have a segment
    assert customers["Segment"].notna().all()


def test_cohort_matrix_in_range():
    ret = pd.read_csv(OUT / "sql_results" / "cohort_retention.csv", index_col=0)
    assert not ret.empty
    assert ret.max().max() <= 100.01
    assert ret.min().min() >= 0


def test_dashboard_file_exists():
    f = OUT / "dashboard" / "dashboard.html"
    assert f.exists() and f.stat().st_size > 1_000_000  # self-contained plotly


def test_kpi_snapshot_produced():
    df = pd.read_csv(OUT / "sql_results" / "kpi_snapshot.csv")
    assert not df.empty
    assert df.iloc[0]["Total_Revenue"] > 0


def test_rfm_reconciles_with_kpi_snapshot():
    kpi = pd.read_csv(OUT / "sql_results" / "kpi_snapshot.csv").iloc[0]
    rfm_cust = pd.read_csv(OUT / "sql_results" / "rfm_customers.csv")
    rfm_seg = pd.read_csv(OUT / "sql_results" / "rfm_segments.csv")
    assert len(rfm_cust) == int(kpi["Total_Customers"])
    assert abs(rfm_seg["Total_Revenue"].sum() - kpi["Total_Revenue"]) < 1.0


def test_monthly_trend_covers_full_year():
    trend = pd.read_csv(OUT / "sql_results" / "q1_monthly_trend.csv")
    kpi = pd.read_csv(OUT / "sql_results" / "kpi_snapshot.csv").iloc[0]
    assert len(trend) == 12
    assert abs(trend["Revenue"].sum() - kpi["Total_Revenue"]) < 1.0