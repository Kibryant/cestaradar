"""
CestaRadar – Data cleaning pipeline.

Reads raw prices from the database, removes outliers,
standardises product names, deduplicates, and writes clean data back.
"""

import logging
import os
import sys
from typing import List

import pandas as pd
from sqlalchemy import text

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from database.connection import engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def load_prices() -> pd.DataFrame:
    """Load all prices joined with product, store, and city info."""
    query = text("""
        SELECT
            p.id          AS price_id,
            pr.name       AS product_name,
            pr.category,
            s.name        AS store_name,
            c.name        AS city,
            c.state,
            p.price,
            p.collected_at
        FROM prices p
        JOIN products pr ON pr.id = p.product_id
        JOIN stores  s  ON s.id  = p.store_id
        JOIN cities  c  ON c.id  = s.city_id
        ORDER BY p.collected_at DESC
    """)
    df = pd.read_sql(query, engine)
    logger.info("Loaded %d price records.", len(df))
    return df


def remove_outliers(df: pd.DataFrame, column: str = "price", z_threshold: float = 3.0) -> pd.DataFrame:
    """Remove statistical outliers using z-score within each product group."""
    cleaned_frames: List[pd.DataFrame] = []

    for product, group in df.groupby("product_name"):
        mean = group[column].mean()
        std = group[column].std()
        if std == 0 or pd.isna(std):
            cleaned_frames.append(group)
            continue
        z_scores = (group[column] - mean).abs() / std
        filtered = group[z_scores < z_threshold]
        removed = len(group) - len(filtered)
        if removed > 0:
            logger.info("Removed %d outliers for '%s'.", removed, product)
        cleaned_frames.append(filtered)

    result = pd.concat(cleaned_frames, ignore_index=True)
    logger.info("After outlier removal: %d records.", len(result))
    return result


def standardise_names(df: pd.DataFrame) -> pd.DataFrame:
    """Standardise product and store names."""
    df["product_name"] = df["product_name"].str.strip().str.title()
    df["store_name"] = df["store_name"].str.strip().str.title()
    df["city"] = df["city"].str.strip().str.title()
    df["state"] = df["state"].str.strip().str.upper()
    return df


def deduplicate(df: pd.DataFrame) -> pd.DataFrame:
    """Remove duplicate price records (same product, store, date)."""
    before = len(df)
    df = df.drop_duplicates(
        subset=["product_name", "store_name", "city", "collected_at"],
        keep="last",
    )
    removed = before - len(df)
    if removed > 0:
        logger.info("Removed %d duplicate records.", removed)
    return df


def run_cleaning() -> pd.DataFrame:
    """Execute the full cleaning pipeline."""
    logger.info("Starting data cleaning pipeline …")

    df = load_prices()
    if df.empty:
        logger.warning("No data to clean.")
        return df

    df = standardise_names(df)
    df = deduplicate(df)
    df = remove_outliers(df)

    logger.info("Cleaning pipeline complete ✓  (%d clean records)", len(df))
    return df


if __name__ == "__main__":
    cleaned = run_cleaning()
    print(f"\nCleaned dataset: {len(cleaned)} records")
    print(cleaned.head(10))
