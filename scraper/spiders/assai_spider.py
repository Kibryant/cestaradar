"""
CestaRadar – Assaí Atacadista spider.

Scrapes product prices from www.assai.com.br using Playwright.
Assaí displays offers and tabloids dynamically, so JS rendering
is required to extract product data.
"""

import logging
import re
from datetime import date
from typing import Generator

import scrapy

from scraper.items import ProductItem

logger = logging.getLogger(__name__)

# ── Search paths and terms ───────────────────────────────────────────────────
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

BASE_URL = "https://www.assai.com.br"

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
]

# Assaí offers/tabloide pages
OFFER_PAGES = [
    f"{BASE_URL}/ofertas",
    f"{BASE_URL}/nossas-lojas",
]


class AssaiSpider(scrapy.Spider):
    """
    Spider for Assaí Atacadista (www.assai.com.br).

    Scrapes the offers/tabloide section using Playwright for JS rendering.
    Also searches for specific product categories when search is available.
    """

    name = "assai"
    allowed_domains = ["www.assai.com.br"]
    store_name = "Assaí Atacadista"
    city = "São Paulo"
    state = "SP"

    custom_settings = {
        "DOWNLOAD_DELAY": 5,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,
        "PLAYWRIGHT_DEFAULT_NAVIGATION_TIMEOUT": 45000,
    }

    def start_requests(self) -> Generator[scrapy.Request, None, None]:
        """Generate Playwright requests for offers pages and search terms."""
        # Scrape offers/tabloide pages
        for url in OFFER_PAGES:
            yield scrapy.Request(
                url=url,
                callback=self.parse_offers,
                meta={
                    "playwright": True,
                    "playwright_include_page": False,
                    "playwright_page_methods": [
                        {"method": "wait_for_timeout", "args": [5000]},
                    ],
                },
                dont_filter=True,
            )

        # Try search for each category
        for term, category in SEARCH_TERMS:
            url = f"{BASE_URL}/busca?q={term}"
            yield scrapy.Request(
                url=url,
                callback=self.parse_search,
                cb_kwargs={"category": category, "term": term},
                meta={
                    "playwright": True,
                    "playwright_include_page": False,
                    "playwright_page_methods": [
                        {"method": "wait_for_timeout", "args": [5000]},
                    ],
                },
                dont_filter=True,
                errback=self.handle_error,
            )

    def parse_offers(
        self,
        response: scrapy.http.Response,
    ) -> Generator[ProductItem, None, None]:
        """Parse the offers/tabloide page."""
        logger.info("Parsing Assaí offers page: %s", response.url)

        # Assaí offer pages may contain product cards or tabloide images
        product_cards = response.css(
            "div[class*='product'], "
            "div[class*='offer'], "
            "div[class*='promo'], "
            "article[class*='product'], "
            "li[class*='product']"
        )

        logger.info("Found %d items on offers page.", len(product_cards))

        for card in product_cards:
            item = self._extract_from_card(card, response, category="Oferta")
            if item:
                yield item

    def parse_search(
        self,
        response: scrapy.http.Response,
        category: str,
        term: str,
    ) -> Generator[ProductItem, None, None]:
        """Parse search results."""
        logger.info("Parsing Assaí search: '%s' (%s)", term, response.url)

        product_cards = response.css(
            "div[class*='product-card'], "
            "div[class*='ProductCard'], "
            "li[class*='product'], "
            "article[class*='product'], "
            "[data-testid*='product']"
        )

        if not product_cards:
            product_cards = response.css(
                "div[class*='shelf'] > div, "
                "div[class*='gallery'] > div, "
                "div[class*='result'] div[class*='item']"
            )

        logger.info("Found %d product cards for '%s'.", len(product_cards), term)

        for card in product_cards:
            item = self._extract_from_card(card, response, category=category)
            if item:
                yield item

        # ── Pagination ───────────────────────────────────────────────────
        next_page = response.css(
            "a[rel='next']::attr(href), "
            "a[class*='next']::attr(href), "
            "a[aria-label*='próxima']::attr(href)"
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

    def _extract_from_card(
        self,
        card: scrapy.Selector,
        response: scrapy.http.Response,
        category: str,
    ) -> ProductItem | None:
        """Extract product data from a generic product card."""
        # Product name
        product_name = (
            card.css(
                "h3::text, h2::text, "
                "span[class*='name']::text, "
                "span[class*='Name']::text, "
                "a[class*='name']::text, "
                "p[class*='product-name']::text, "
                "div[class*='title']::text"
            ).get("")
            .strip()
        )

        if not product_name:
            all_text = " ".join(card.css("::text").getall()).strip()
            if len(all_text) > 5:
                product_name = all_text[:200]
            else:
                return None

        # Price
        price = (
            card.css(
                "span[class*='price']::text, "
                "span[class*='Price']::text, "
                "div[class*='price']::text, "
                "span[class*='value']::text, "
                "p[class*='price']::text, "
                "strong[class*='price']::text"
            ).get("")
            .strip()
        )

        if not price:
            card_text = " ".join(card.css("::text").getall())
            match = re.search(r"R\$\s*([\d.,]+)", card_text)
            if match:
                price = match.group(1)

        if not price:
            return None

        # Product URL
        href = card.css("a::attr(href)").get("")
        product_url = response.urljoin(href) if href else None

        brand = self._extract_brand(product_name)
        unit = self._extract_unit(product_name)

        return ProductItem(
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

    def handle_error(self, failure: scrapy.http.Response) -> None:
        """Log errors gracefully."""
        logger.warning("Request failed: %s", failure.request.url)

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
