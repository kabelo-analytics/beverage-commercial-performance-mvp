# Beverage Commercial Performance MVP (South Africa)

A compact, decision-led analytics project that mirrors **real-world FMCG / beverage commercial analytics** in South Africa.
It produces **weekly decision signals** (not ML hype): what’s selling, where profit comes from, how promos perform, and where stockouts cluster.

## Purpose
This repo is intentionally small so you can ship fast and iterate weekly:
- Business-first KPIs: **Revenue, Units, Gross Profit, Stockout rate, Promo share**
- Clean processed tables for **Power BI**
- A simple pipeline you can improve weekly without scope creep

> **MVP rule:** one dataset → one KPI pipeline → one dashboard page → iterate weekly.

---

## Dataset (synthetic, locally-shaped)
The dataset is synthetic but designed with realistic patterns:
- weekend demand effects (especially tavern trade)
- month-end / month-start **pay-week** spike
- fixed-date South African public holiday spikes (proxy)
- seasonality (Summer/Autumn/Winter/Spring)
- promotions + discounting
- stockout events

### Raw files (in `data/raw/`)
- `fact_sales_daily.csv` – daily facts by **date × province × channel × SKU**
- `dim_product.csv` – brand/category/pack size + cost/price proxies
- `dim_calendar.csv` – weekend/pay-week/holiday/season features

---

## MVP questions
1. What is happening to **sales and profit** week-over-week?
2. Which **SKUs** contribute most to gross profit (and what’s moving)?
3. How do **province × channel** segments compare (performance matrix)?
4. Do **promotions** create uplift or just discount volume?
5. Where do **stockout events** cluster (risk hotspots)?

---
data-analytics, python, pandas, matplotlib, power-bi, fmcg, retail-analytics, business-intelligence, portfolio

## Pipeline output (created by `src/build_kpis.py`)
Running the script creates 4 processed tables in `data/processed/`:

1) **`sales_weekly.csv`**
- Weekly totals by **week_start × province × channel × category**
- Use for: trend + matrix + KPI cards

2) **`sku_movers.csv`**
- Weekly SKU performance plus **week-over-week** deltas
- Use for: top 10 SKU table, movers

3) **`promo_lift.csv`**
- Promo vs non-promo average units + **lift %**
- Use for: promo lift bar

4) **`stockout_risk.csv`**
- Stockout rate + simple risk score (rate × volume weight)
- Use for: risk hotspots and prioritization

---

## How to run
From the repo root:

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
# source .venv/bin/activate

pip install -r requirements.txt
python src/build_kpis.py
```

---

## Dashboard mapping (Power BI)
Build a **single-page MVP dashboard** from the processed tables:

### KPI cards (from `sales_weekly.csv`)
- Revenue: `sum(revenue)`
- Units: `sum(units)`
- Gross Profit: `sum(gross_profit)`
- Stockout rate: `average(stockout_rate)`
- Promo share: `average(promo_share)`

### Trend (weekly)
From `sales_weekly.csv`:
- Line chart: `week_start` vs `revenue` and `units`

### Matrix (province × channel)
From `sales_weekly.csv`:
- Rows: `province`
- Columns: `channel`
- Values: `revenue`, `units`, `gross_profit`

### SKU table (Top 10 by gross profit)
From `sku_movers.csv`:
- Filter to the **latest** `week_start`
- Sort by `gross_profit` (descending)
- Show: `sku_name, brand, category, units, revenue, gross_profit, gp_wow_change`

### Promo lift bar
From `promo_lift.csv`:
- Values: `lift_pct_units`
- Axis: `category` (and/or `channel`)

---

## Weekly iteration (keep it tight)
Add **one** improvement per week:
- Week 2: estimate “lost sales” from stockouts (simple assumption)
- Week 3: channel mix shift metric
- Week 4: baseline forecast (rolling average) + error tracking

---

## Notes
- This repo is **foundational commercial analytics** (what teams need before ML).
- Outputs are structured to be pasted into **Power BI** quickly.
