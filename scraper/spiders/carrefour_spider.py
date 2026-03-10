"""
CestaRadar – Carrefour spider.

Scrapes product prices from mercado.carrefour.com.br using Scrapy.
The Carrefour site runs on VTEX and renders product data in HTML,
so standard CSS selectors work without requiring Playwright.
"""

import logging
import re
from datetime import date
from typing import Generator

import scrapy

from scraper.items import ProductItem

logger = logging.getLogger(__name__)

# ── Categories to scrape ─────────────────────────────────────────────────────
CATEGORIES = [
    ("arroz", "Grãos"),
    ("feijao", "Grãos"),
    ("acucar", "Doces"),
    ("oleo-de-soja", "Óleos"),
    ("cafe", "Bebidas"),
    ("leite", "Laticínios"),
    ("farinha-de-trigo", "Farinhas"),
    ("macarrao", "Massas"),
    ("manteiga", "Laticínios"),
    ("frango", "Carnes"),
]

BASE_URL = "https://mercado.carrefour.com.br"

# Regex helpers
PRICE_RE = re.compile(r"R\$\s*([\d.,]+)")
WEIGHT_RE = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(kg|g|ml|l|un|und|litro|litros)",
    re.IGNORECASE,
)


class CarrefourSpider(scrapy.Spider):
    """
    Spider for Carrefour Brasil (mercado.carrefour.com.br).

    Navigates category search pages and extracts product name, price,
    brand (from product title), and weight/unit information.
    """

    name = "carrefour"
    allowed_domains = ["mercado.carrefour.com.br"]
    store_name = "Carrefour"
    city = "São Paulo"
    state = "SP"

    custom_settings = {
        "DOWNLOAD_DELAY": 3,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,
        # Disable Playwright for this spider (VTEX renders HTML server-side)
        "DOWNLOAD_HANDLERS": {
            "http": "scrapy.core.downloader.handlers.http.HTTPDownloadHandler",
            "https": "scrapy.core.downloader.handlers.http.HTTPDownloadHandler",
        },
    }

    def start_requests(self) -> Generator[scrapy.Request, None, None]:
        """Generate requests for each food category."""
        for slug, category in CATEGORIES:
            url = f"{BASE_URL}/{slug}"
            yield scrapy.Request(
                url=url,
                callback=self.parse_category,
                cb_kwargs={"category": category, "slug": slug},
                dont_filter=True,
            )

    def parse_category(
        self,
        response: scrapy.http.Response,
        category: str,
        slug: str,
    ) -> Generator[ProductItem, None, None]:
        """Parse a category listing page and extract products."""
        logger.info("Parsing Carrefour category: %s (%s)", slug, response.url)

        # VTEX stores typically render product cards with structured data.
        # We look for common VTEX product-card patterns.
        product_cards = response.css(
            "div[class*='product'] a[href*='/produto/'], "
            "section[class*='product'] a[href*='/produto/'], "
            "article a[href*='/produto/']"
        )

        if not product_cards:
            # Fallback: try to grab any link that points to a product page
            product_cards = response.css("a[href*='/produto/']")

        seen_urls: set[str] = set()

        for card in product_cards:
            href = card.attrib.get("href", "")
            product_url = response.urljoin(href) if href else None

            if not product_url or product_url in seen_urls:
                continue
            seen_urls.add(product_url)

            # Extract all text from the card
            card_text = " ".join(card.css("::text").getall()).strip()
            if not card_text:
                continue

            # Extract product name (full card text is usually the product name)
            product_name = card_text

            # Try to extract price
            price_text = card.css(
                "span[class*='price']::text, "
                "span[class*='Price']::text, "
                "div[class*='price']::text"
            ).getall()
            price_str = " ".join(price_text).strip()

            # If price not found in specific selectors, search full card text
            if not price_str:
                match = PRICE_RE.search(card_text)
                if match:
                    price_str = match.group(1)
                    # Remove price from product name
                    product_name = PRICE_RE.sub("", product_name).strip()

            if not price_str:
                continue

            # Extract brand from product name (usually the last word before weight)
            brand = self._extract_brand(product_name)

            # Extract unit/weight
            unit = self._extract_unit(product_name)

            # Clean product name (remove extra whitespace)
            product_name = re.sub(r"\s+", " ", product_name).strip()
            # Remove common noise words
            for noise in ["Adicionar", "Patrocinado", "Comprar"]:
                product_name = product_name.replace(noise, "").strip()

            if product_name and price_str:
                yield ProductItem(
                    product_name=product_name,
                    brand=brand,
                    price=price_str,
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
            "a[class*='next']::attr(href)"
        ).get()

        if next_page:
            yield scrapy.Request(
                url=response.urljoin(next_page),
                callback=self.parse_category,
                cb_kwargs={"category": category, "slug": slug},
            )

    @staticmethod
    def _extract_brand(name: str) -> str | None:
        """Try to extract brand from product name.

        Brazilian product names often follow: 'Product Type Brand Weight'
        e.g. 'Arroz Branco Camil Tipo 1 5kg'
        """
        known_brands = [
            "Camil", "Tio João", "Prato Fino", "Solito", "Carrefour",
            "Nestlé", "Nesfit", "Seara", "Sadia", "Perdigão",
            "Qualitá", "Bunge", "Liza", "Soya", "Melitta",
            "Pilão", "3 Corações", "Italac", "Piracanjuba",
            "Dona Benta", "Sol", "Renata", "Barilla", "Adria",
            "Elegê", "Parmalat", "Vigor", "Presidente",
        ]
        for brand in known_brands:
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
