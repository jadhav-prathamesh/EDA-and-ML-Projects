"""Step 4: Self-contained interactive dashboard (single HTML, no server needed).

Reads the analytics SQLite warehouse and produces output/dashboard/dashboard.html
with Plotly. Open the file in any browser - tab navigation and hover tooltips work offline.
"""
import sqlite3
import pandas as pd
from pathlib import Path

import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "dashboard"
OUT.mkdir(parents=True, exist_ok=True)

TEAL = "#0e7c7b"
GOLD = "#e0a458"
NAVY = "#1f2a44"
GRAY = "#9b9b9b"
palette = [TEAL, GOLD, "#5b6ee1", "#d45769", "#3d9970", "#c05fa8",
           "#8f5c3a", "#7cb342", "#455a64", "#9b9b9b"]

con = sqlite3.connect(ROOT / "output" / "analytics.db")


def q(sql):
    return pd.read_sql_query(sql, con)


# --------------------------------------------------------------- data load
monthly = q("""
    SELECT Month_Name,
           COUNT(DISTINCT TransactionID) AS Orders,
           ROUND(SUM(Revenue), 2) AS Revenue,
           ROUND(SUM(Revenue) / COUNT(DISTINCT TransactionID), 2) AS AOV
    FROM fact_orders GROUP BY Month_Name
""")

cat = q("""
    SELECT Product_Category,
           ROUND(SUM(Revenue), 2) AS Revenue,
           COUNT(DISTINCT TransactionID) AS Orders
    FROM fact_orders GROUP BY Product_Category ORDER BY Revenue DESC
""")

wkd = q("""
    SELECT Weekday, COUNT(DISTINCT TransactionID) AS Orders,
           ROUND(SUM(Revenue), 2) AS Revenue
    FROM fact_orders GROUP BY Weekday
""")

coupon = q("""
    SELECT Product_Category,
           ROUND(100.0 * SUM(CASE WHEN Coupon_Status='Used' THEN 1 ELSE 0 END) / COUNT(*), 2) AS Used_pct,
           ROUND(100.0 * SUM(CASE WHEN Coupon_Status='Clicked' THEN 1 ELSE 0 END) / COUNT(*), 2) AS Clicked_pct
    FROM fact_orders GROUP BY Product_Category
""")

geo = q("""
    SELECT d.Location,
           ROUND(SUM(o.Revenue), 2) AS Revenue,
           COUNT(DISTINCT o.TransactionID) AS Orders,
           ROUND(SUM(o.Revenue) / COUNT(DISTINCT o.TransactionID), 2) AS AOV
    FROM fact_orders o JOIN dim_customers d USING (CustomerID)
    GROUP BY d.Location ORDER BY Revenue DESC
""")

rfm = pd.read_csv(OUT.parent / "sql_results" / "rfm_segments.csv", index_col=0).reset_index()

marketing = q("""
    WITH weekly AS (
        SELECT strftime('%Y-W%W', Transaction_Date) AS Week,
               ROUND(SUM(Revenue), 2) AS Revenue
        FROM fact_orders GROUP BY Week
    ), spend AS (
        SELECT strftime('%Y-W%W', Date) AS Week,
               ROUND(SUM(Online_Spend + Offline_Spend), 2) AS Mkt
        FROM dim_marketing GROUP BY Week
    )
    SELECT w.Week, w.Revenue, s.Mkt FROM weekly w JOIN spend s USING (Week)
""")

kpi = q("""
    SELECT COUNT(DISTINCT TransactionID) AS Orders,
           COUNT(DISTINCT CustomerID) AS Customers,
           ROUND(SUM(Revenue), 2) AS Revenue,
           ROUND(SUM(Revenue) / COUNT(DISTINCT TransactionID), 2) AS AOV,
           ROUND(SUM(Revenue) / COUNT(DISTINCT CustomerID), 2) AS Rev_Per_Customer,
           ROUND(100.0 * SUM(CASE WHEN Coupon_Status='Used' THEN 1 ELSE 0 END) / COUNT(*), 1) AS Coupon_Use_pct
    FROM fact_orders
""")


def style(fig, title, height=430):
    fig.update_layout(
        template="plotly_white",
        title=dict(text=title, x=0.02, font=dict(size=16, color=NAVY)),
        margin=dict(t=60, b=50, l=10, r=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0.02, font=dict(size=11)),
        height=height,
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#eef1f5")
    return fig


# ------------------------------------------------------------- tab 1: overview
fig_cat = go.Figure(go.Bar(x=cat.head(8).Product_Category, y=cat.head(8).Revenue,
                           marker_color=palette,
                           text=cat.head(8).Revenue.map(lambda v: f"${v/1e6:.1f}M"),
                           textposition="outside"))
style(fig_cat, "Top 8 Categories by Revenue")

fig_month = go.Figure()
fig_month.add_bar(x=monthly.Month_Name, y=monthly.Revenue, name="Revenue",
                  marker_color=TEAL,
                  text=monthly.Revenue.map(lambda v: f"${v/1e6:.1f}M"), textposition="outside")
fig_month.add_scatter(x=monthly.Month_Name, y=monthly.AOV, name="Avg Order Value",
                      yaxis="y2", mode="lines+markers", line=dict(color=GOLD, width=3))
fig_month.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False))
style(fig_month, "Monthly Revenue and AOV")

fig_wkd = go.Figure(go.Bar(x=wkd.Weekday, y=wkd.Revenue, marker_color=palette,
                           text=wkd.Revenue.map(lambda v: f"${v/1e6:.1f}M"),
                           textposition="outside"))
style(fig_wkd, "Revenue by Day of Week")

fig_geo1 = go.Figure(go.Bar(x=geo.Location, y=geo.Revenue, marker_color=TEAL,
                            text=geo.Revenue.map(lambda v: f"${v/1e6:.1f}M"),
                            textposition="outside"))
style(fig_geo1, "Revenue by Location")

# ------------------------------------------------------------- tab 2: coupons
fig_coupon = go.Figure()
fig_coupon.add_bar(x=coupon.head(10).Product_Category, y=coupon.head(10).Used_pct,
                   name="Coupon redeemed %", marker_color=TEAL)
fig_coupon.add_bar(x=coupon.head(10).Product_Category, y=coupon.head(10).Clicked_pct,
                   name="Clicked but not redeemed %", marker_color=GRAY)
fig_coupon.update_layout(barmode="group")
style(fig_coupon, "Coupon Effectiveness by Category", height=480)

# ------------------------------------------------------------- tab 3: geography
fig_geo2 = go.Figure()
fig_geo2.add_bar(x=geo.Location, y=geo.Revenue, name="Revenue", marker_color=TEAL,
                 text=geo.Revenue.map(lambda v: f"${v/1e6:.1f}M"), textposition="outside")
fig_geo2.add_scatter(x=geo.Location, y=geo.AOV, name="AOV", yaxis="y2",
                     mode="lines+markers", line=dict(color=GOLD, width=3))
fig_geo2.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False))
style(fig_geo2, "Revenue and AOV by Location", height=460)

# ------------------------------------------------------------- tab 4: RFM
fig_rfm = go.Figure()
fig_rfm.add_bar(x=rfm["Segment"], y=rfm["Total_Revenue"], name="Segment revenue",
                marker_color=palette,
                text=rfm["Total_Revenue"].map(lambda v: f"${v/1e6:.2f}M"), textposition="outside")
fig_rfm.add_scatter(x=rfm["Segment"], y=rfm["Customers"], name="Customers", yaxis="y2",
                    mode="lines+markers", line=dict(color=GOLD, width=3))
fig_rfm.update_layout(yaxis2=dict(overlaying="y", side="right", showgrid=False))
style(fig_rfm, "RFM Segments: Revenue vs Customer Count", height=460)

fig_rfm2 = go.Figure(go.Pie(labels=rfm["Segment"], values=rfm["Total_Revenue"],
                            hole=0.45, marker=dict(colors=palette),
                            textinfo="label+percent"))
style(fig_rfm2, "Revenue Share by RFM Segment", height=460)

# ------------------------------------------------------------- tab 5: marketing
fig_mkt = go.Figure()
fig_mkt.add_bar(x=marketing.Week, y=marketing.Mkt, name="Marketing spend", marker_color=GRAY)
fig_mkt.add_scatter(x=marketing.Week, y=marketing.Revenue, name="Revenue",
                    line=dict(color=TEAL, width=3))
fig_mkt.update_xaxes(type="category")
style(fig_mkt, "Weekly Marketing Spend vs Revenue", height=460)

# ------------------------------------------------------------- tab 6: retention
retention = pd.read_csv(OUT.parent / "sql_results" / "cohort_retention.csv", index_col=0)
cohort_sizes = pd.read_csv(OUT.parent / "sql_results" / "cohort_sizes.csv")

z = retention.values.astype(float)
fig_ret = go.Figure(go.Heatmap(
    z=z, x=[f"M+{i}" for i in retention.columns], y=[f"{c}  ({n} cust)" for c, n in
        zip(retention.index, cohort_sizes.set_index("Cohort_Month").loc[retention.index, "Customers"])],
    colorscale=[[0, "#ffffff"], [0.5, "#b8dfdc"], [1, TEAL]],
    zmin=0, zmax=30, text=[[f"{v:.1f}%" if not pd.isna(v) else "" for v in row] for row in z],
    texttemplate="%{text}", hovertemplate="%{y}<br>%{x}: %{z:.1f}%<extra></extra>",
))
style(fig_ret, "Customer Retention by Cohort Month (% of cohort buying again)", height=560)
fig_ret.update_layout(yaxis=dict(autorange="reversed"))

# ------------------------------------------------------------- assemble HTML
def fig_html(fig, include_js=False):
    return fig.to_html(full_html=False, include_plotlyjs=include_js, config={"displayModeBar": False})


page1 = fig_html(fig_month, include_js=True)
page2 = fig_html(fig_cat, include_js=False)

body = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>E-Commerce Sales Dashboard</title>
<style>
  :root {{ --teal:#0e7c7b; --navy:#1f2a44; --bg:#f4f6f9; }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ font-family:'Segoe UI', Arial, sans-serif; background:var(--bg); color:var(--navy); }}
  header {{ background:linear-gradient(90deg,#0e7c7b,#145e5e); color:#fff; padding:20px 32px; }}
  header h1 {{ font-size:21px; }}
  header p {{ opacity:.85; font-size:13px; margin-top:4px; }}
  .tabs {{ background:#fff; border-bottom:2px solid var(--teal); padding:0 32px; display:flex; gap:4px; position:sticky; top:0; z-index:5; }}
  .tab {{ padding:13px 18px; font-weight:600; font-size:14px; color:#5a6675; cursor:pointer; border-bottom:3px solid transparent; margin-bottom:-2px; }}
  .tab.active {{ color:var(--teal); border-bottom-color:var(--teal); }}
  main {{ max-width:1280px; margin:0 auto; padding:24px; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:14px; margin-bottom:24px; }}
  .kpi {{ background:#fff; border-radius:12px; padding:16px 18px; box-shadow:0 1px 3px rgba(31,42,68,.08); }}
  .kpi .lbl {{ font-size:11px; color:#7a8595; font-weight:600; text-transform:uppercase; letter-spacing:.5px; }}
  .kpi .val {{ font-size:24px; font-weight:800; margin-top:5px; }}
  .kpi .sub {{ font-size:12px; color:var(--teal); margin-top:4px; font-weight:600; }}
  .panel {{ background:#fff; border-radius:12px; box-shadow:0 1px 3px rgba(31,42,68,.08); padding:6px 10px 10px; }}
  .page {{ display:none; }}
  .page.active {{ display:block; }}
  .grid2 {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; }}
  @media (max-width:900px) {{ .grid2 {{ grid-template-columns:1fr; }} }}
  footer {{ text-align:center; color:#8a95a5; font-size:12px; padding:24px; }}
</style>
</head>
<body>
<header>
  <h1>Google Store E-Commerce - Sales &amp; Customer Analytics (2019)</h1>
  <p>53k line items &middot; 25k orders &middot; 1.5k customers &middot; built with Python (pandas + SQL) + Plotly</p>
</header>
<div class="tabs">
  <div class="tab active" data-tab="p1">1&nbsp;Overview</div>
  <div class="tab" data-tab="p2">2&nbsp;Coupons</div>
  <div class="tab" data-tab="p3">3&nbsp;Geography</div>
  <div class="tab" data-tab="p4">4&nbsp;RFM Segments</div>
  <div class="tab" data-tab="p5">5&nbsp;Marketing</div>
  <div class="tab" data-tab="p6">6&nbsp;Retention</div>
</div>
<main>
  <div class="kpis">
    <div class="kpi"><div class="lbl">Total Revenue</div><div class="val">${kpi.Revenue[0]/1e6:.2f}M</div><div class="sub">${kpi.Revenue[0]:,.0f} USD</div></div>
    <div class="kpi"><div class="lbl">Orders</div><div class="val">{kpi.Orders[0]:,.0f}</div><div class="sub">{kpi.Orders[0]/12:,.0f} per month avg</div></div>
    <div class="kpi"><div class="lbl">Customers</div><div class="val">{kpi.Customers[0]:,.0f}</div><div class="sub">{kpi.Orders[0]/kpi.Customers[0]:.1f} orders / customer</div></div>
    <div class="kpi"><div class="lbl">Avg Order Value</div><div class="val">${kpi.AOV[0]:,.0f}</div><div class="sub">${kpi.Rev_Per_Customer[0]:,.0f} lifetime per customer</div></div>
    <div class="kpi"><div class="lbl">Coupon Redemption</div><div class="val">{kpi.Coupon_Use_pct[0]:.1f}%</div><div class="sub">of all line items</div></div>
  </div>

  <div class="page p1 active">
    <div class="grid2">
      <div class="panel">{page1}</div>
      <div class="panel">{page2}</div>
    </div>
    <div class="grid2" style="margin-top:18px">
      <div class="panel">{fig_html(fig_wkd)}</div>
      <div class="panel">{fig_html(fig_geo1)}</div>
    </div>
  </div>

  <div class="page p2">
    <div class="panel">{fig_html(fig_coupon)}</div>
  </div>

  <div class="page p3">
    <div class="panel">{fig_html(fig_geo2)}</div>
  </div>

  <div class="page p4">
    <div class="grid2">
      <div class="panel">{fig_html(fig_rfm)}</div>
      <div class="panel">{fig_html(fig_rfm2)}</div>
    </div>
  </div>

  <div class="page p5">
    <div class="panel">{fig_html(fig_mkt)}</div>
  </div>

  <div class="page p6">
    <div class="panel">{fig_html(fig_ret)}</div>
  </div>
</main>
<footer>End-to-end analytics project - cleaning, SQL, RFM, dashboard. Data: e-commerce case study dataset.</footer>
<script>
  document.querySelectorAll('.tab').forEach(t => t.addEventListener('click', () => {{
    document.querySelectorAll('.tab').forEach(x => x.classList.remove('active'));
    document.querySelectorAll('.page').forEach(x => x.classList.remove('active'));
    t.classList.add('active');
    document.querySelector('.' + t.dataset.tab).classList.add('active');
  }}));
</script>
</body>
</html>"""

out_path = OUT / "dashboard.html"
out_path.write_text(body)
con.close()
print(f"Dashboard written -> {out_path} ({out_path.stat().st_size/1e6:.1f} MB)")
