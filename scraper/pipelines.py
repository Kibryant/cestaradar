"""
CestaRadar – Scrapy pipelines.

CleaningPipeline       – normalises text and prices.
DeduplicationPipeline  – drops duplicate items within a single run.
DatabasePipeline       – persists items to PostgreSQL.
"""

import logging
import re
import os
import sys
from datetime import date
from typing import Set, Tuple

# Ensure project root is in path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from scrapy import Spider
from scrapy.exceptions import DropItem

from database.connection import SessionLocal
from database.models import Product, Store, City, Price

logger = logging.getLogger(__name__)


class CleaningPipeline:
    """Normalises product names, prices, and metadata."""

    # Regex to extract numeric price from strings like "R$ 12,99" or "12.99"
    _price_re = re.compile(r"[\d]+[.,]?\d*")

    def process_item(self, item: dict, spider: Spider) -> dict:
        # ── Clean product name ───────────────────────────────────────────
        raw_name = item.get("product_name", "")
        if not raw_name:
            raise DropItem("Missing product_name")
        item["product_name"] = raw_name.strip()

        # ── Clean price ──────────────────────────────────────────────────
        raw_price = str(item.get("price", ""))
        # Handle Brazilian format: "1.234,56" → "1234.56"
        normalised = raw_price.replace(".", "").replace(",", ".")
        match = self._price_re.search(normalised)
        if not match:
            raise DropItem(f"Cannot parse price: {raw_price}")
        price_val = float(match.group())
        if price_val <= 0:
            raise DropItem(f"Invalid price: {price_val}")
        item["price"] = round(price_val, 2)

        # ── Clean store / city ───────────────────────────────────────────
        item["store_name"] = item.get("store_name", "Desconhecido").strip()
        item["city"] = item.get("city", "Desconhecida").strip()
        item["state"] = item.get("state", "XX").strip().upper()

        # ── Clean optional fields ────────────────────────────────────────
        item["brand"] = (item.get("brand") or "").strip() or None
        item["category"] = (item.get("category") or "").strip() or None
        item["unit"] = (item.get("unit") or "").strip() or None
        item["product_url"] = (item.get("product_url") or "").strip() or None

        if not item.get("collected_at"):
            item["collected_at"] = date.today().isoformat()

        return item


class DeduplicationPipeline:
    """Drops duplicate items within a single spider run."""

    def __init__(self) -> None:
        self.seen: Set[Tuple[str, str, str]] = set()

    def process_item(self, item: dict, spider: Spider) -> dict:
        key = (
            item.get("product_name", ""),
            item.get("store_name", ""),
            str(item.get("collected_at", "")),
        )
        if key in self.seen:
            raise DropItem(f"Duplicate: {item.get('product_name')} @ {item.get('store_name')}")
        self.seen.add(key)
        return item


class DatabasePipeline:
    """Persists cleaned items into PostgreSQL via SQLAlchemy."""

    def open_spider(self, spider: Spider) -> None:
        self.session = SessionLocal()
        self._batch_count = 0
        logger.info("DatabasePipeline: session opened.")

    def close_spider(self, spider: Spider) -> None:
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            logger.exception("Error committing final batch.")
        finally:
            self.session.close()
            logger.info("DatabasePipeline: session closed. Total items: %d", self._batch_count)

    def process_item(self, item: dict, spider: Spider) -> dict:
        try:
            # Get or create city
            city = (
                self.session.query(City)
                .filter_by(name=item["city"], state=item["state"])
                .first()
            )
            if not city:
                city = City(name=item["city"], state=item["state"])
                self.session.add(city)
                self.session.flush()

            # Get or create store
            store = (
                self.session.query(Store)
                .filter_by(name=item["store_name"], city_id=city.id)
                .first()
            )
            if not store:
                store = Store(name=item["store_name"], city_id=city.id)
                self.session.add(store)
                self.session.flush()

            # Get or create product (use name as unique key)
            product = (
                self.session.query(Product)
                .filter_by(name=item["product_name"])
                .first()
            )
            if not product:
                product = Product(
                    name=item["product_name"],
                    brand=item.get("brand"),
                    category=item.get("category"),
                    unit=item.get("unit"),
                )
                self.session.add(product)
                self.session.flush()
            else:
                # Update brand/category/unit if they were missing
                if not product.brand and item.get("brand"):
                    product.brand = item["brand"]
                if not product.category and item.get("category"):
                    product.category = item["category"]
                if not product.unit and item.get("unit"):
                    product.unit = item["unit"]

            # Create price record
            price = Price(
                product_id=product.id,
                store_id=store.id,
                price=item["price"],
                product_url=item.get("product_url"),
                collected_at=item["collected_at"],
            )
            self.session.add(price)
            self._batch_count += 1

            # Commit every 50 items for efficiency
            if self._batch_count % 50 == 0:
                self.session.commit()
                logger.info("Committed batch (%d items so far).", self._batch_count)

            logger.debug(
                "Saved: %s @ %s = R$ %.2f",
                item["product_name"],
                item["store_name"],
                item["price"],
            )
        except Exception:
            self.session.rollback()
            logger.exception("Error saving item: %s", item.get("product_name"))

        return item
