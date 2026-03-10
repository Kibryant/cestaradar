"""
CestaRadar – Data transformation pipeline.

Calculates aggregated metrics from cleaned price data:
  • Average prices per product / city / store
  • Monthly price variation (inflation)
  • Cheapest store rankings
  • Price increase alerts
"""

import logging
import os
import sys
from datetime import date, timedelta

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from data_pipeline.clean_data import run_cleaning

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def average_prices_by_product(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate average price per product (latest date)."""
    latest_date = df["collected_at"].max()
    latest = df[df["collected_at"] == latest_date]
    result = (
        latest.groupby("product_name")["price"]
        .agg(["mean", "min", "max", "count"])
        .reset_index()
        .rename(columns={"mean": "avg_price", "min": "min_price", "max": "max_price"})
        .round(2)
    )
    return result


def average_prices_by_city(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate average basket price per city."""
    latest_date = df["collected_at"].max()
    latest = df[df["collected_at"] == latest_date]
    result = (
        latest.groupby(["city", "state"])["price"]
        .mean()
        .reset_index()
        .rename(columns={"price": "avg_price"})
        .sort_values("avg_price")
        .round(2)
    )
    return result


def cheapest_stores(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """Rank stores by average basket price (cheapest first)."""
    latest_date = df["collected_at"].max()
    latest = df[df["collected_at"] == latest_date]
    result = (
        latest.groupby(["store_name", "city", "state"])["price"]
        .mean()
        .reset_index()
        .rename(columns={"price": "avg_price"})
        .sort_values("avg_price")
        .head(top_n)
        .round(2)
    )
    return result


def monthly_variation(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate month-over-month price variation per product."""
    df = df.copy()
    df["collected_at"] = pd.to_datetime(df["collected_at"])
    df["month"] = df["collected_at"].dt.to_period("M")

    monthly = (
        df.groupby(["product_name", "month"])["price"]
        .mean()
        .reset_index()
        .rename(columns={"price": "avg_price"})
    )
    monthly = monthly.sort_values(["product_name", "month"])
    monthly["variation_pct"] = (
        monthly.groupby("product_name")["avg_price"]
        .pct_change()
        .mul(100)
        .round(2)
    )
    return monthly


def inflation_index(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate a simple local inflation index based on basket prices."""
    df = df.copy()
    df["collected_at"] = pd.to_datetime(df["collected_at"])
    df["month"] = df["collected_at"].dt.to_period("M")

    basket = (
        df.groupby("month")["price"]
        .mean()
        .reset_index()
        .rename(columns={"price": "avg_basket_price"})
    )
    basket = basket.sort_values("month")
    if not basket.empty:
        base = basket.iloc[0]["avg_basket_price"]
        basket["index"] = (basket["avg_basket_price"] / base * 100).round(2)
        basket["variation_pct"] = basket["avg_basket_price"].pct_change().mul(100).round(2)
    return basket


def price_alerts(df: pd.DataFrame, threshold_pct: float = 10.0) -> pd.DataFrame:
    """
    Detect products whose price increased more than `threshold_pct`%
    from the previous week.
    """
    df = df.copy()
    df["collected_at"] = pd.to_datetime(df["collected_at"])
    today = df["collected_at"].max()
    one_week_ago = today - timedelta(days=7)

    recent = df[df["collected_at"] >= one_week_ago]
    old = df[(df["collected_at"] < one_week_ago) & (df["collected_at"] >= one_week_ago - timedelta(days=7))]

    if recent.empty or old.empty:
        return pd.DataFrame(columns=["product_name", "old_avg", "new_avg", "change_pct"])

    recent_avg = recent.groupby("product_name")["price"].mean()
    old_avg = old.groupby("product_name")["price"].mean()

    comparison = pd.DataFrame({"new_avg": recent_avg, "old_avg": old_avg}).dropna()
    comparison["change_pct"] = ((comparison["new_avg"] - comparison["old_avg"]) / comparison["old_avg"] * 100).round(2)

    alerts = comparison[comparison["change_pct"].abs() >= threshold_pct].reset_index()
    alerts = alerts.sort_values("change_pct", ascending=False)
    return alerts


def run_transformations() -> dict[str, pd.DataFrame]:
    """Execute all transformations and return results."""
    logger.info("Starting data transformation pipeline …")

    df = run_cleaning()
    if df.empty:
        logger.warning("No data to transform.")
        return {}

    results = {
        "average_by_product": average_prices_by_product(df),
        "average_by_city": average_prices_by_city(df),
        "cheapest_stores": cheapest_stores(df),
        "monthly_variation": monthly_variation(df),
        "inflation_index": inflation_index(df),
        "price_alerts": price_alerts(df),
    }

    for name, result_df in results.items():
        logger.info("  %s: %d rows", name, len(result_df))

    logger.info("Transformation pipeline complete ✓")
    return results


if __name__ == "__main__":
    results = run_transformations()
    for name, df in results.items():
        print(f"\n{'='*60}")
        print(f"  {name.upper()}")
        print(f"{'='*60}")
        print(df.head(10).to_string(index=False))
