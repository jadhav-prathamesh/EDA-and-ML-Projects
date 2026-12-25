<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:062c30,50:0e7c7b,100:14b8a6&height=175&section=header&text=EDA%20%26%20ML%20Projects&fontSize=38&fontColor=ffffff&fontAlignY=38&desc=Reproducible%20E-Commerce%20Analytics%20Pipeline%20%C2%B7%20SQLite%20Warehouse%20%C2%B7%20RFM%20%26%20Cohort%20Analysis&descSize=14&descColor=ccfbf1&descAlignY=63" width="100%" alt="EDA and ML Projects Banner"/>

<br/>

[![Live Dashboard](https://img.shields.io/badge/Live%20Dashboard-GitHub%20Pages-0e7c7b?style=for-the-badge&logo=githubpages&logoColor=white)](https://jadhav-prathamesh.github.io/EDA-and-ML-Projects/)
[![CI](https://github.com/jadhav-prathamesh/EDA-and-ML-Projects/actions/workflows/ci.yml/badge.svg?style=for-the-badge)](https://github.com/jadhav-prathamesh/EDA-and-ML-Projects/actions/workflows/ci.yml)
[![Tests](https://img.shields.io/badge/tests-10%20passing-14b8a6?style=for-the-badge&logo=pytest&logoColor=white)](tests/test_pipeline.py)
[![Explore the diagram](https://img.shields.io/badge/Explore%20the%20diagram-GitDiagram-6d28d9?style=for-the-badge&logo=mermaid&logoColor=white)](https://gitdiagram.com/jadhav-prathamesh/EDA-and-ML-Projects)
[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](requirements.txt)
[![License: MIT](https://img.shields.io/badge/License-MIT-f59e0b?style=for-the-badge)](LICENSE)

<br/>

**A reproducible e-commerce analytics pipeline that cleans raw order, customer, coupon, and marketing data into a SQLite warehouse, runs 8 SQL business queries, segments customers with RFM & cohort retention, and ships a standalone interactive Plotly dashboard.**

[🌐 **Live Dashboard**](https://jadhav-prathamesh.github.io/EDA-and-ML-Projects/) &nbsp;·&nbsp;
[📐 **Architecture**](#-architecture) &nbsp;·&nbsp;
[📊 **Verified Insights**](#-verified-business-insights) &nbsp;·&nbsp;
[⚙️ **Quick Start**](#-quick-start) &nbsp;·&nbsp;
[📓 **EDA Notebook**](#-eda-masterclass-notebook)

</div>

---

## 🎯 The Problem

E-commerce transaction datasets span multiple formats (CSV + Excel) at different grains (line-item orders, daily ad spend, monthly category coupons, customer demographics). Naive joins cause **double-counted shipping charges** and broken KPIs, while one-off notebooks are hard to reproduce or share with non-technical stakeholders.

This repository solves that with a **single-command pipeline** (`make all`) backed by **contract tests** verifying zero null keys and exact order-level shipping allocation (`SUM(Revenue)` per order == `Order_Revenue`), outputting both clean CSVs and a self-contained HTML dashboard hosted on GitHub Pages.

---

## 📌 At a Glance *(2019 E-Commerce Dataset)*

| 💰 Total Revenue | 🛒 Total Orders | 👥 Customers | 🧾 Avg Order Value | 📦 Units Sold |
| :---: | :---: | :---: | :---: | :---: |
| **`$4,891,316.76`** | **`25,061`** | **`1,468`** | **`$195.18`** | **`238,033`** |

> All numbers above come directly from [`output/sql_results/kpi_snapshot.csv`](output/sql_results/kpi_snapshot.csv) after running the pipeline.

---

## 📐 Architecture

### Pipeline Flowchart

```mermaid
flowchart LR
    classDef source fill:#334155,stroke:#94a3b8,color:#ffffff,stroke-width:1.5px
    classDef script fill:#0f766e,stroke:#5eead4,color:#ffffff,stroke-width:1.5px
    classDef store fill:#1d4ed8,stroke:#93c5fd,color:#ffffff,stroke-width:2px
    classDef output fill:#6d28d9,stroke:#c4b5fd,color:#ffffff,stroke-width:1.5px
    classDef test fill:#047857,stroke:#6ee7b7,color:#ffffff,stroke-width:1.5px

    Data["data/<br/>5 raw CSV/XLSX files"]:::source
    S1["01_prepare.py<br/>Clean & allocate shipping"]:::script
    DB[("output/analytics.db<br/>SQLite star schema")]:::store
    S2["02_sql_analysis.py<br/>8 SQL business queries"]:::script
    S3["03_rfm.py<br/>RFM 7-segment scoring"]:::script
    S5["05_cohort.py<br/>Cohort retention matrix"]:::script
    CSVs[("output/sql_results/<br/>13 committed CSVs")]:::store
    S4["04_dashboard.py<br/>Plotly 6-tab builder"]:::script
    HTML["dashboard.html<br/>GitHub Pages live site"]:::output
    Tests["tests/test_pipeline.py<br/>10 contract tests"]:::test

    Data --> S1 --> DB
    DB --> S2 --> CSVs
    DB --> S3 --> CSVs
    DB --> S5 --> CSVs
    CSVs --> S4 --> HTML
    DB -.-> Tests
    CSVs -.-> Tests
    HTML -.-> Tests
```

### Revenue Allocation Invariant

Shipping is charged **once per order**, while `fact_orders` is stored at line-item grain. `scripts/01_prepare.py` allocates each order's shipping proportionally across its lines so:

```
SUM(Revenue) per TransactionID  ==  Order_Revenue   (max diff < 0.01, enforced by pytest)
```

---

## 📊 Verified Business Insights

All metrics below were recalculated by running the pipeline against `data/` and verified in `output/sql_results/`:

| # | Insight | Source CSV |
| :-: | :--- | :--- |
| 1 | **Strong Q4 seasonality:** December (`$544,500`) and November (`$526,669`) are **~1.68×** the May trough (`$323,998`) and **~1.28×** January (`$425,764`). | `q1_monthly_trend.csv` |
| 2 | **Pareto concentration:** Top 20% (`294` of `1,468` customers) generate **`60.83%`** of total revenue. | `q4_pareto_customers.csv` |
| 3 | **Category mix:** **Nest-USA** drives **`53.8%`** of revenue (`$2.63M`, AOV `$226.43`); **Apparel** drives volume (`8,129` orders, AOV `$79.24`). | `q2_category_performance.csv` |
| 4 | **Cohort retention:** Average **M+1 retention is `9.7%`**, rising to **`12.5%` at M+6** due to returning Q4/seasonal buyers. | `cohort_retention.csv` |
| 5 | **RFM revenue split:** **Champions** (`9.3%` of customers) produce **`30.7%`** of revenue; **At-Risk / Low-Value** (`31.1%`) produce **`6.6%`**. | `rfm_segments.csv` |

### RFM Segment Summary

| Segment | Customers | Share of Customers | Total Revenue | Share of Revenue | Avg Recency *(days)* |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Loyal Customers** | `307` | `20.9%` | `$1,537,758.69` | `31.4%` | `68.0` |
| **Champions** | `137` | `9.3%` | `$1,499,488.62` | `30.7%` | `26.4` |
| **Cant Lose Them** | `246` | `16.8%` | `$1,173,812.42` | `24.0%` | `228.4` |
| **At-Risk / Low-Value** | `457` | `31.1%` | `$322,258.68` | `6.6%` | `229.7` |
| **New Customers** | `256` | `17.4%` | `$197,999.22` | `4.0%` | `64.9` |
| **Potential Loyalists** | `34` | `2.3%` | `$83,664.99` | `1.7%` | `59.2` |
| **Hibernating High-Value** | `31` | `2.1%` | `$76,334.28` | `1.6%` | `243.2` |

---

## 🛠️ Tech Stack

<div align="center">

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-222222?style=for-the-badge&logo=githubpages&logoColor=white)

</div>

---

## ⚙️ Quick Start

```bash
git clone https://github.com/jadhav-prathamesh/EDA-and-ML-Projects.git
cd EDA-and-ML-Projects

python -m venv .venv
source .venv/bin/activate          # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Run the entire pipeline + contract tests (or: make all)
python scripts/01_prepare.py
python scripts/02_sql_analysis.py
python scripts/03_rfm.py
python scripts/05_cohort.py
python scripts/04_dashboard.py
python -m pytest tests/ -v
```

Open `output/dashboard/dashboard.html` in any browser — it is fully standalone (4.4 MB, embedded Plotly).

### Running the EDA Notebook

```bash
cd notebooks && jupyter notebook EDA_Masterclass_Ecommerce.ipynb
```

---

## 🔧 Configuration

No API keys, database servers, or `.env` files are required.

| Setting | Default | Purpose |
| :--- | :--- | :--- |
| `PYTHON` *(Makefile)* | `python3` | Override Python binary (e.g. `make all PYTHON=python`) |
| `output/analytics.db` | Regenerated | Local SQLite warehouse (gitignored; rebuilt by `01_prepare.py`) |
| `gh-pages` branch | Auto-served | Hosts `output/dashboard/dashboard.html` as GitHub Pages `index.html` |

---

## 📂 Project Structure

```text
.
├── .github/workflows/ci.yml            # Runs full pipeline + pytest on push/PR
├── data/                               # 5 raw e-commerce source files + case-study docs
├── notebooks/
│   └── EDA_Masterclass_Ecommerce.ipynb # 12-part pre-executed EDA notebook
├── scripts/
│   ├── 01_prepare.py                   # Clean raw data & build SQLite star schema
│   ├── 02_sql_analysis.py              # 8 SQL business queries (CTEs, windows, JOINs)
│   ├── 03_rfm.py                       # Recency-Frequency-Monetary segmentation
│   ├── 05_cohort.py                    # Monthly cohort retention matrix
│   └── 04_dashboard.py                 # Build standalone 6-tab Plotly HTML dashboard
├── output/
│   ├── dashboard/dashboard.html        # Standalone interactive dashboard (GitHub Pages)
│   └── sql_results/                    # 13 committed CSV outputs
├── tests/
│   └── test_pipeline.py                # 10 contract & reconciliation tests
├── Makefile                            # One-command pipeline + test runner
├── requirements.txt
└── LICENSE                             # MIT License (code & analysis)
```

---

## 📓 EDA Masterclass Notebook

`notebooks/EDA_Masterclass_Ecommerce.ipynb` walks through 12 parts on the same 2019 e-commerce dataset: data loading, grain & dtypes, missing-value auditing, univariate/bivariate/multivariate EDA, hypothesis testing (Mann-Whitney U), time-series decomposition, RFM-lite analysis, 30 EDA interview Q&As, and practical routines.

> **Note:** Earlier prose in this README cited `~2.4×` (Dec vs. Q2) and `~2.6×` (Dec vs. Jan) prior to the per-order shipping-allocation fix. Current pipeline numbers (`1.68×` Dec vs. May trough, `1.28×` Dec vs. Jan) supersede those earlier figures.

## ⚠️ Limitations & Data Note

- **Single-year dataset (2019):** Only 12 months of transactions are present, so multi-year seasonality and YoY retention cannot be separated from calendar effects.
- **Unpinned lower bounds in `requirements.txt`:** Ranges like `pandas>=2.0` work on Python 3.12/3.13 today; pin exact versions if strict long-term reproducibility is needed.
- **Dataset license:** Code and analysis are under the [MIT License](LICENSE). The included e-commerce case-study datasets are for educational use only and are not covered by the MIT license.

---

<div align="center">

Built by [Prathamesh Jadhav](https://github.com/jadhav-prathamesh) · [LinkedIn](https://www.linkedin.com/in/prathmesh--jadhav)

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:14b8a6,50:0e7c7b,100:062c30&height=85&section=footer" width="100%" alt="Footer Wave"/>

</div>
