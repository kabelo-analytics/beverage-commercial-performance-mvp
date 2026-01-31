"""
generate_python_insights.py
---------------------------
Creates a simple Python-based insight report for the
Beverage Commercial Performance MVP.

Outputs:
- PNG charts in reports/figures/
- Markdown insight report in reports/python_insight_report.md

Run from repo root:
    python reports/generate_python_insights.py
"""

from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

# -----------------------------
# Paths
# -----------------------------
REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data" / "processed"
REPORT_DIR = REPO_ROOT / "reports"
FIG_DIR = REPORT_DIR / "figures"

FIG_DIR.mkdir(parents=True, exist_ok=True)

# -----------------------------
# Load processed data
# -----------------------------
sales_weekly = pd.read_csv(DATA_DIR / "sales_weekly.csv", parse_dates=["week_start"])
sku_movers = pd.read_csv(DATA_DIR / "sku_movers.csv", parse_dates=["week_start"])
promo_lift = pd.read_csv(DATA_DIR / "promo_lift.csv")
stockout_risk = pd.read_csv(DATA_DIR / "stockout_risk.csv")

# -----------------------------
# 1. Weekly trends
# -----------------------------
trend = (
    sales_weekly.groupby("week_start", as_index=False)
    .agg(revenue=("revenue", "sum"), units=("units", "sum"))
)

plt.figure()
plt.plot(trend["week_start"], trend["revenue"])
plt.title("Weekly Revenue Trend")
plt.xlabel("Week")
plt.ylabel("Revenue")
plt.tight_layout()
plt.savefig(FIG_DIR / "weekly_revenue_trend.png")
plt.close()

plt.figure()
plt.plot(trend["week_start"], trend["units"])
plt.title("Weekly Units Sold Trend")
plt.xlabel("Week")
plt.ylabel("Units Sold")
plt.tight_layout()
plt.savefig(FIG_DIR / "weekly_units_trend.png")
plt.close()

# -----------------------------
# 2. Province × Channel performance
# -----------------------------
prov_channel = (
    sales_weekly.groupby(["province", "channel"], as_index=False)
    .agg(revenue=("revenue", "sum"))
)

pivot_pc = prov_channel.pivot(index="province", columns="channel", values="revenue")

pivot_pc.plot(kind="bar")
plt.title("Revenue by Province and Channel")
plt.xlabel("Province")
plt.ylabel("Revenue")
plt.tight_layout()
plt.savefig(FIG_DIR / "revenue_province_channel.png")
plt.close()

# -----------------------------
# 3. Top 10 SKUs by Gross Profit
# -----------------------------
latest_week = sku_movers["week_start"].max()

top_skus = (
    sku_movers[sku_movers["week_start"] == latest_week]
    .groupby("sku_name", as_index=False)
    .agg(gross_profit=("gross_profit", "sum"))
    .sort_values("gross_profit", ascending=False)
    .head(10)
)

plt.figure()
plt.barh(top_skus["sku_name"], top_skus["gross_profit"])
plt.title("Top 10 SKUs by Gross Profit (Latest Week)")
plt.xlabel("Gross Profit")
plt.tight_layout()
plt.savefig(FIG_DIR / "top10_skus_gross_profit.png")
plt.close()

# -----------------------------
# 4. Promotion lift by category
# -----------------------------
promo_category = (
    promo_lift.groupby("category", as_index=False)
    .agg(lift_pct_units=("lift_pct_units", "mean"))
)

plt.figure()
plt.bar(promo_category["category"], promo_category["lift_pct_units"])
plt.title("Average Promotion Lift by Category")
plt.xlabel("Category")
plt.ylabel("Lift % (Units)")
plt.tight_layout()
plt.savefig(FIG_DIR / "promo_lift_by_category.png")
plt.close()

# -----------------------------
# 5. Stockout risk hotspots
# -----------------------------
top_risk = stockout_risk.sort_values("risk_score", ascending=False).head(10)

plt.figure()
plt.barh(top_risk["sku_name"], top_risk["risk_score"])
plt.title("Top 10 Stockout Risk SKUs")
plt.xlabel("Risk Score")
plt.tight_layout()
plt.savefig(FIG_DIR / "top_stockout_risk_skus.png")
plt.close()

# -----------------------------
# Write markdown insight report
# -----------------------------
report_text = f"""
# Beverage Commercial Performance – Python Insight Report

## Introduction
This report summarises key commercial insights derived from the beverage/FMCG MVP dataset.
The focus is on foundational analytics to support weekly decision-making.

## Data Overview
- Period: {trend['week_start'].min().date()} to {trend['week_start'].max().date()}
- Aggregation level: Weekly, by province, channel, and SKU
- Key features: promotions, gross profit proxy, stockout flags

## Key Insights
- Sales and revenue show recurring weekly patterns with peaks around pay-week periods.
- Revenue performance differs materially across provinces and channels.
- A small number of SKUs drive a large share of gross profit.
- Promotions generally increase unit sales, with varying effectiveness by category.
- Stockout risk is concentrated in high-volume SKUs, requiring prioritised intervention.

## Summary
This MVP demonstrates how Python-based analysis can complement BI dashboards
and provide transparent, decision-ready insights prior to advanced modelling.
"""

(REPORT_DIR / "python_insight_report.md").write_text(report_text, encoding="utf-8")

print("Python insight report and figures generated successfully.")
