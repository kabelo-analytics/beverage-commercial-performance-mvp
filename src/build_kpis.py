#!/usr/bin/env python3
"""
Beverage Commercial Performance MVP (South Africa)
--------------------------------------------------
This script builds 4 processed tables from the raw CSVs so you can
commit results immediately and build a simple Power BI dashboard.

Run (from repo root):
    python src/build_kpis.py
"""

from __future__ import annotations
import sys
from pathlib import Path
import pandas as pd
import numpy as np


# --- Paths ---
REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = REPO_ROOT / "data" / "raw"
OUT_DIR = REPO_ROOT / "data" / "processed"
OUT_DIR.mkdir(parents=True, exist_ok=True)

FACT_PATH = RAW_DIR / "fact_sales_daily.csv"
PROD_PATH = RAW_DIR / "dim_product.csv"
CAL_PATH  = RAW_DIR / "dim_calendar.csv"


# --- Small helpers ---
def require_columns(df: pd.DataFrame, required: list[str], name: str) -> None:
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"[{name}] Missing columns: {missing}")

def safe_div(a: float, b: float) -> float:
    return float(a / b) if b else 0.0


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    # Load
    fact = pd.read_csv(FACT_PATH, parse_dates=["date"])
    prod = pd.read_csv(PROD_PATH)
    cal  = pd.read_csv(CAL_PATH, parse_dates=["date"])

    # Validate expected columns (MVP)
    require_columns(
        fact,
        ["date","province","channel","sku_id","units_sold","unit_price",
         "promo_flag","stockout_flag","revenue","cogs","gross_profit"],
        "fact_sales_daily.csv"
    )
    require_columns(
        prod,
        ["sku_id","sku_name","brand","category","pack_size","unit_cost","list_price"],
        "dim_product.csv"
    )
    require_columns(
        cal,
        ["date","is_weekend","payweek_flag","is_public_holiday","season"],
        "dim_calendar.csv"
    )

    # Minimal type cleanup
    for col in ["units_sold","promo_flag","stockout_flag"]:
        fact[col] = pd.to_numeric(fact[col], errors="coerce").fillna(0).astype(int)
    for col in ["unit_price","revenue","cogs","gross_profit"]:
        fact[col] = pd.to_numeric(fact[col], errors="coerce").fillna(0.0)

    return fact, prod, cal


def print_kpi_cards(fact: pd.DataFrame) -> None:
    """Console KPI cards (useful sanity checks + README numbers if you want)."""
    revenue = float(fact["revenue"].sum())
    units = int(fact["units_sold"].sum())
    gp = float(fact["gross_profit"].sum())

    stockout_rate = safe_div(float(fact["stockout_flag"].sum()), float(len(fact)))
    promo_share = safe_div(float(fact["promo_flag"].sum()), float(len(fact)))

    print("\n=== KPI Cards (Dataset-wide) ===")
    print(f"Revenue:       {revenue:,.2f}")
    print(f"Units:         {units:,d}")
    print(f"Gross Profit:  {gp:,.2f}")
    print(f"Stockout rate: {stockout_rate*100:.2f}% (rows with stockout_flag=1)")
    print(f"Promo share:   {promo_share*100:.2f}% (rows with promo_flag=1)")


# ---------------------------
# 1) sales_weekly.csv
# ---------------------------
def build_sales_weekly(fact: pd.DataFrame, prod: pd.DataFrame) -> pd.DataFrame:
    """
    Weekly totals by week_start × province × channel × category.
    Use for:
      - Trend: weekly revenue & units
      - Matrix: province × channel performance
    """
    df = fact.merge(prod[["sku_id","category"]], on="sku_id", how="left")
    df["week_start"] = df["date"].dt.to_period("W-MON").dt.start_time  # week starts Monday

    weekly = (
        df.groupby(["week_start","province","channel","category"], as_index=False)
          .agg(
              units=("units_sold","sum"),
              revenue=("revenue","sum"),
              gross_profit=("gross_profit","sum"),
              promo_events=("promo_flag","sum"),
              stockout_events=("stockout_flag","sum"),
              rows=("sku_id","size"),
          )
    )

    # Rates for KPI cards in BI
    weekly["stockout_rate"] = weekly["stockout_events"] / weekly["rows"]
    weekly["promo_share"] = weekly["promo_events"] / weekly["rows"]
    return weekly


# ---------------------------
# 2) sku_movers.csv
# ---------------------------
def build_sku_movers(fact: pd.DataFrame, prod: pd.DataFrame) -> pd.DataFrame:
    """
    SKU weekly performance with WoW changes.
    Use for:
      - SKU table: Top 10 by gross profit (filter to latest week_start)
      - Movers: biggest WoW changes in units / profit
    """
    df = fact.merge(prod[["sku_id","sku_name","brand","category","pack_size"]], on="sku_id", how="left")
    df["week_start"] = df["date"].dt.to_period("W-MON").dt.start_time

    sku_week = (
        df.groupby(["week_start","province","channel","sku_id","sku_name","brand","category","pack_size"], as_index=False)
          .agg(
              units=("units_sold","sum"),
              revenue=("revenue","sum"),
              gross_profit=("gross_profit","sum")
          )
          .sort_values(["province","channel","sku_id","week_start"])
    )

    # WoW deltas per province/channel/sku
    sku_week["units_prev"] = sku_week.groupby(["province","channel","sku_id"])["units"].shift(1).fillna(0)
    sku_week["gp_prev"] = sku_week.groupby(["province","channel","sku_id"])["gross_profit"].shift(1).fillna(0)

    sku_week["units_wow_change"] = sku_week["units"] - sku_week["units_prev"]
    sku_week["gp_wow_change"] = sku_week["gross_profit"] - sku_week["gp_prev"]

    return sku_week


# ---------------------------
# 3) promo_lift.csv
# ---------------------------
def build_promo_lift(fact: pd.DataFrame, prod: pd.DataFrame) -> pd.DataFrame:
    """
    Promo lift (MVP-simple):
      Compare average units on promo rows vs non-promo rows.
    Output by channel × category for a bar chart.
    """
    df = fact.merge(prod[["sku_id","category"]], on="sku_id", how="left")

    grouped = (
        df.groupby(["channel","category","promo_flag"], as_index=False)
          .agg(avg_units=("units_sold","mean"), n=("units_sold","size"))
    )

    promo = grouped[grouped["promo_flag"]==1].rename(columns={"avg_units":"avg_units_promo","n":"n_promo"}).drop(columns=["promo_flag"])
    non   = grouped[grouped["promo_flag"]==0].rename(columns={"avg_units":"avg_units_non_promo","n":"n_non_promo"}).drop(columns=["promo_flag"])

    out = promo.merge(non, on=["channel","category"], how="outer").fillna(0)

    # Lift % = (promo - non) / non
    out["lift_pct_units"] = out.apply(
        lambda r: safe_div(r["avg_units_promo"] - r["avg_units_non_promo"], r["avg_units_non_promo"]) * 100,
        axis=1
    ).round(2)

    return out


# ---------------------------
# 4) stockout_risk.csv
# ---------------------------
def build_stockout_risk(fact: pd.DataFrame, prod: pd.DataFrame) -> pd.DataFrame:
    """
    Stockout hotspots by province × channel × SKU.
    Use for:
      - Risk table
      - Prioritization list (where to intervene first)
    """
    df = fact.merge(prod[["sku_id","sku_name","brand","category"]], on="sku_id", how="left")

    out = (
        df.groupby(["province","channel","sku_id","sku_name","brand","category"], as_index=False)
          .agg(
              days=("date","nunique"),
              units=("units_sold","sum"),
              revenue=("revenue","sum"),
              gross_profit=("gross_profit","sum"),
              stockout_events=("stockout_flag","sum"),
              promo_events=("promo_flag","sum"),
          )
    )
    out["stockout_rate"] = (out["stockout_events"] / out["days"]).round(4)

    # Simple risk score: stockout_rate weighted by demand volume
    out["risk_score"] = (out["stockout_rate"] * np.log1p(out["units"])).round(4)
    out["risk_rank"] = out.groupby(["province","channel"])["risk_score"].rank(ascending=False, method="dense").astype(int)

    return out.sort_values(["province","channel","risk_rank"])


def main() -> None:
    fact, prod, cal = load_inputs()

    # KPI cards (console)
    print_kpi_cards(fact)

    # Build tables
    sales_weekly  = build_sales_weekly(fact, prod)
    sku_movers    = build_sku_movers(fact, prod)
    promo_lift    = build_promo_lift(fact, prod)
    stockout_risk = build_stockout_risk(fact, prod)

    # Save to data/processed/
    sales_weekly.to_csv(OUT_DIR / "sales_weekly.csv", index=False)
    sku_movers.to_csv(OUT_DIR / "sku_movers.csv", index=False)
    promo_lift.to_csv(OUT_DIR / "promo_lift.csv", index=False)
    stockout_risk.to_csv(OUT_DIR / "stockout_risk.csv", index=False)

    print("\nSaved processed tables to:", OUT_DIR)
    print(" - sales_weekly.csv")
    print(" - sku_movers.csv")
    print(" - promo_lift.csv")
    print(" - stockout_risk.csv")

    # Mapping to your requested visuals
    print("\n=== Dashboard mapping (simple) ===")
    print("KPI cards: sum(revenue), sum(units), sum(gross_profit), avg(stockout_rate), avg(promo_share)  [sales_weekly]")
    print("Trend:     week_start vs revenue and units  [sales_weekly]")
    print("Matrix:    province × channel with revenue/units/gross_profit  [sales_weekly]")
    print("SKU table: filter sku_movers to latest week_start; sort gross_profit desc; take top 10")
    print("Promo lift bar: lift_pct_units by category/channel  [promo_lift]")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("\nERROR:", e)
        sys.exit(1)
