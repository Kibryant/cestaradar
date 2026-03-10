"""
CestaRadar – Main spider for collecting basic food basket prices.

This spider generates realistic demo price data for development and testing.
In production, replace the `start_requests` / `parse` methods with actual
website-targetted logic using CSS/XPath selectors.
"""

import logging
import random
from datetime import date, timedelta
from typing import Any, Generator

import scrapy

from scraper.items import ProductItem

logger = logging.getLogger(__name__)

# ── Reference data for demo generation ───────────────────────────────────────

PRODUCTS_PRICES: dict[str, tuple[float, float]] = {
    "Arroz (5kg)": (18.0, 30.0),
    "Feijão Carioca (1kg)": (6.0, 12.0),
    "Óleo de Soja (900ml)": (5.0, 10.0),
    "Açúcar Cristal (1kg)": (3.5, 7.0),
    "Café em Pó (500g)": (10.0, 22.0),
    "Leite Integral (1L)": (4.0, 8.0),
    "Farinha de Trigo (1kg)": (4.0, 8.0),
    "Macarrão Espaguete (500g)": (3.0, 7.0),
    "Sal Refinado (1kg)": (2.0, 5.0),
    "Manteiga (200g)": (6.0, 14.0),
    "Pão Francês (kg)": (12.0, 22.0),
    "Carne Bovina (kg)": (30.0, 60.0),
}

STORES_BY_CITY: dict[tuple[str, str], list[str]] = {
    ("São Paulo", "SP"): ["Supermercado Extra", "Carrefour", "Pão de Açúcar"],
    ("Rio de Janeiro", "RJ"): ["Supermercado Guanabara", "Supermercado Mundial"],
    ("Belo Horizonte", "MG"): ["Supermercado BH"],
    ("Curitiba", "PR"): ["Supermercado Condor"],
    ("Porto Alegre", "RS"): ["Supermercado Zaffari"],
    ("Salvador", "BA"): ["Supermercado Bom Preço"],
    ("Brasília", "DF"): ["Supermercado Atacadão"],
    ("Recife", "PE"): ["Supermercado Bompreço"],
    ("Fortaleza", "CE"): ["Supermercado São Luiz"],
    ("Manaus", "AM"): ["Supermercado DB"],
}


class CestaBasicaSpider(scrapy.Spider):
    """
    Spider that collects basic food basket prices.

    In demo mode (default), it generates realistic random prices.
    Set `self.demo_mode = False` and configure `start_urls` for real scraping.
    """

    name = "cestabasica"
    allowed_domains: list[str] = []
    start_urls: list[str] = ["https://example.com"]
    demo_mode: bool = True

    # Number of historical days to generate in demo mode
    custom_settings = {
        "LOG_LEVEL": "INFO",
    }

    def __init__(self, days: int = 30, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.days = int(days)

    def start_requests(self) -> Generator[scrapy.Request, None, None]:
        if self.demo_mode:
            logger.info(
                "Running in DEMO mode – generating %d days of price data.", self.days
            )
            # Yield a dummy request so Scrapy triggers the callback
            yield scrapy.Request(
                url="https://example.com",
                callback=self.parse_demo,
                dont_filter=True,
            )
        else:
            for url in self.start_urls:
                yield scrapy.Request(url=url, callback=self.parse)

    def parse_demo(self, response: scrapy.http.Response) -> Generator[ProductItem, None, None]:
        """Generate realistic demo price data."""
        today = date.today()

        for day_offset in range(self.days):
            current_date = today - timedelta(days=day_offset)

            for (city, state), stores in STORES_BY_CITY.items():
                for store_name in stores:
                    for product_name, (min_price, max_price) in PRODUCTS_PRICES.items():
                        # Add some randomness + slight upward trend over time
                        trend_factor = 1 + (day_offset * 0.001)  # slight price increase going back
                        base_price = random.uniform(min_price, max_price)
                        # Add per-store variation
                        store_variation = random.uniform(0.95, 1.05)
                        # Add per-city variation (some cities are more expensive)
                        city_factor = 1.0
                        if city in ("São Paulo", "Rio de Janeiro"):
                            city_factor = random.uniform(1.05, 1.15)
                        elif city in ("Manaus",):
                            city_factor = random.uniform(1.10, 1.25)

                        final_price = round(
                            base_price * trend_factor * store_variation * city_factor,
                            2,
                        )

                        item = ProductItem(
                            product_name=product_name,
                            price=final_price,
                            store_name=store_name,
                            city=city,
                            state=state,
                            collected_at=current_date.isoformat(),
                            product_url="demo://generated",
                        )
                        yield item

        logger.info("Demo data generation complete ✓")

    def parse(self, response: scrapy.http.Response) -> Generator[ProductItem, None, None]:
        """
        Parse a real supermarket page.

        Override this method with site-specific selectors. Example structure:

            for product_div in response.css("div.product-card"):
                yield ProductItem(
                    product_name=product_div.css("h3::text").get(),
                    price=product_div.css("span.price::text").get(),
                    store_name="Store Name",
                    city="City",
                    state="ST",
                    collected_at=date.today().isoformat(),
                    url=response.url,
                )
        """
        logger.warning(
            "Real parsing not implemented. Override parse() with site-specific logic."
        )
        return
        yield  # type: ignore[misc]  # make this a generator
