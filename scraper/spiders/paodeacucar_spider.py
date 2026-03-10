"""
CestaRadar – Pão de Açúcar spider.

Scrapes product prices from www.paodeacucar.com using Playwright
(the site is a JavaScript SPA that returns 403 for static requests).
"""

import logging
import re
from datetime import date
from typing import Generator

import scrapy

from scraper.items import ProductItem

logger = logging.getLogger(__name__)

# ── Search terms for basic food basket items ─────────────────────────────────
SEARCH_TERMS = [
    ("arroz", "Grãos"),
    ("feijão", "Grãos"),
    ("açúcar", "Doces"),
    ("óleo de soja", "Óleos"),
    ("café", "Bebidas"),
    ("leite", "Laticínios"),
    ("farinha de trigo", "Farinhas"),
    ("macarrão", "Massas"),
    ("manteiga", "Laticínios"),
    ("frango", "Carnes"),
]

BASE_URL = "https://www.paodeacucar.com"

WEIGHT_RE = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(kg|g|ml|l|un|und|litro|litros)",
    re.IGNORECASE,
)

KNOWN_BRANDS = [
    "Camil", "Tio João", "Prato Fino", "Qualitá",
    "Nestlé", "Pilão", "Melitta", "3 Corações",
    "Italac", "Piracanjuba", "Parmalat", "Elegê",
    "Dona Benta", "Sol", "Renata", "Barilla", "Adria",
    "Sadia", "Perdigão", "Seara", "Aurora",
    "Soya", "Liza", "Bunge", "Vigor", "Presidente",
    "Pão de Açúcar", "Taeq",
]


class PaoDeAcucarSpider(scrapy.Spider):
    """
    Spider for Pão de Açúcar (www.paodeacucar.com).

    Uses Playwright to render JS-heavy search pages and extracts products.
    """

    name = "paodeacucar"
    allowed_domains = ["www.paodeacucar.com"]
    store_name = "Pão de Açúcar"
    city = "São Paulo"
    state = "SP"

    custom_settings = {
        "DOWNLOAD_DELAY": 5,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,
        "PLAYWRIGHT_DEFAULT_NAVIGATION_TIMEOUT": 45000,
    }

    def start_requests(self) -> Generator[scrapy.Request, None, None]:
        """Generate Playwright requests for each search term."""
        for term, category in SEARCH_TERMS:
            url = f"{BASE_URL}/busca?terms={term}"
            yield scrapy.Request(
                url=url,
                callback=self.parse_search,
                cb_kwargs={"category": category, "term": term},
                meta={
                    "playwright": True,
                    "playwright_include_page": False,
                    "playwright_page_methods": [
                        {
                            "method": "wait_for_timeout",
                            "args": [5000],
                        },
                    ],
                },
                dont_filter=True,
            )

    def parse_search(
        self,
        response: scrapy.http.Response,
        category: str,
        term: str,
    ) -> Generator[ProductItem, None, None]:
        """Parse search results rendered by Playwright."""
        logger.info("Parsing Pão de Açúcar search: '%s' (%s)", term, response.url)

        # Common CSS patterns for product cards in GPA group sites
        product_cards = response.css(
            "[data-testid*='product'], "
            "div[class*='product-card'], "
            "div[class*='ProductCard'], "
            "li[class*='product'], "
            "article[class*='product']"
        )

        if not product_cards:
            # Broader fallback
            product_cards = response.css(
                "div[class*='shelf'] > div, "
                "div[class*='gallery'] > div, "
                "div[class*='search-result'] div[class*='item']"
            )

        logger.info("Found %d product cards for '%s'.", len(product_cards), term)

        for card in product_cards:
            # Extract product name
            product_name = (
                card.css(
                    "h3::text, h2::text, "
                    "span[class*='name']::text, "
                    "span[class*='Name']::text, "
                    "a[class*='name']::text, "
                    "p[class*='product-name']::text"
                ).get("")
                .strip()
            )

            if not product_name:
                # Try getting all text from the card
                all_text = " ".join(card.css("::text").getall()).strip()
                if len(all_text) > 5:
                    product_name = all_text[:200]
                else:
                    continue

            # Extract price
            price = (
                card.css(
                    "span[class*='price']::text, "
                    "span[class*='Price']::text, "
                    "div[class*='price']::text, "
                    "span[class*='value']::text, "
                    "p[class*='price']::text"
                ).get("")
                .strip()
            )

            if not price:
                # Try regex on all card text
                card_text = " ".join(card.css("::text").getall())
                match = re.search(r"R\$\s*([\d.,]+)", card_text)
                if match:
                    price = match.group(1)

            if not price:
                continue

            # Extract product URL
            href = card.css("a::attr(href)").get("")
            product_url = response.urljoin(href) if href else None

            # Extract brand and unit
            brand = self._extract_brand(product_name)
            unit = self._extract_unit(product_name)

            yield ProductItem(
                product_name=product_name,
                brand=brand,
                price=price,
                unit=unit,
                category=category,
                store_name=self.store_name,
                city=self.city,
                state=self.state,
                collected_at=date.today().isoformat(),
                product_url=product_url,
            )

        # ── Pagination ───────────────────────────────────────────────────
        next_page = response.css(
            "a[rel='next']::attr(href), "
            "button[class*='next']::attr(data-url), "
            "a[class*='next']::attr(href), "
            "a[aria-label*='próxima']::attr(href), "
            "a[aria-label*='Next']::attr(href)"
        ).get()

        if next_page:
            yield scrapy.Request(
                url=response.urljoin(next_page),
                callback=self.parse_search,
                cb_kwargs={"category": category, "term": term},
                meta={
                    "playwright": True,
                    "playwright_include_page": False,
                    "playwright_page_methods": [
                        {"method": "wait_for_timeout", "args": [5000]},
                    ],
                },
            )

    @staticmethod
    def _extract_brand(name: str) -> str | None:
        """Extract brand from product name."""
        for brand in KNOWN_BRANDS:
            if brand.lower() in name.lower():
                return brand
        return None

    @staticmethod
    def _extract_unit(name: str) -> str | None:
        """Extract unit/weight from product name."""
        match = WEIGHT_RE.search(name)
        if match:
            return f"{match.group(1)}{match.group(2).lower()}"
        return None
