# 📊 EDA and ML Projects

A collection of **case-study driven** Exploratory Data Analysis (EDA) and Machine Learning projects. The first project is a complete, hands-on **EDA masterclass** taught on a real e-commerce dataset (a full year of online store transactions).

---

## 📁 Project 1: EDA Masterclass — E-Commerce Case Study

> **File:** `EDA_Masterclass_Ecommerce.ipynb`

A comprehensive, fully-executed Jupyter notebook that teaches every core EDA concept **on real data** — with rich markdown explanations, visualizations, business insights, interview questions, and pro tips.

### 🎯 What the notebook covers

| Part | Topic |
|---|---|
| 1–2 | Setup, loading 5 datasets (CSV + Excel) |
| 3 | Data structure: `info()`, `describe()`, dtypes, date parsing, the *grain* concept |
| 4 | Data quality: missing values (MCAR/MAR/MNAR), duplicates, type corrections |
| 5 | Univariate analysis: skewness, kurtosis, histograms, boxplots, log-transforms |
| 6–7 | Bivariate analysis: revenue engineering, correlation heatmaps, hypothesis tests (Mann-Whitney U), crosstabs |
| 8 | Multivariate analysis: pairplots, faceting, category × month heatmap |
| 9 | Time-series EDA: monthly trends, seasonal decomposition, marketing spend vs revenue |
| 10 | Customer analysis: RFM-lite, tenure buckets, gender/location spend |
| 11 | **30 most-asked EDA interview questions** with model answers |
| 12 | **Tips & tricks**: 15-minute first-touch routine, golden rules, code shortcuts |

### 📊 Datasets used (E-Commerce — 2019)

| File | Description | Rows |
|---|---|---|
| `Online_Sales.csv` | Transaction-level order data (10 features) | ~53k |
| `CustomersData.xlsx` | Customer demographics (gender, location, tenure) | ~1.5k |
| `Discount_Coupon.csv` | Monthly category-wise discount coupons | 204 |
| `Marketing_Spend.csv` | Daily offline + online marketing spend | 365 |
| `Tax_amount.xlsx` | GST % per product category | 20 |

### 🔍 Key insights found (summary)

- **December revenue ≈ 2.6× January** — strong holiday seasonality
- **Nest-USA** leads revenue (high AOV); **Apparel** leads volume (low AOV)
- Online marketing spend correlates with revenue more than offline spend (with seasonal confounding)
- Longer customer tenure → higher spending
- Coupon usage rates vary significantly by product category

### 🚀 How to run

```bash
# Install dependencies
pip install pandas numpy matplotlib seaborn scipy statsmodels scikit-learn openpyxl

# Launch the notebook (run it from the folder containing the data files)
jupyter notebook EDA_Masterclass_Ecommerce.ipynb
```

> 💡 The notebook is pre-executed, so all outputs and charts are already visible — study first, re-run to experiment.

---

## 📈 Upcoming Projects

- Customer segmentation (RFM + K-Means clustering)
- Sales forecasting (time-series modeling)
- Coupon effectiveness / A/B testing analysis
- Marketing spend ROI modeling

---

## 🧰 Tech Stack

Python · Pandas · NumPy · Matplotlib · Seaborn · SciPy · Statsmodels · scikit-learn · Jupyter

## 📄 License

Educational use. Data is provided for case-study learning purposes.

---

**Author:** [Prathamesh Jadhav](https://github.com/jadhav-prathamesh)
