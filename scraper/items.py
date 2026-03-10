"""
CestaRadar – Scrapy item definitions.

Defines the data structures that flow through the scraping pipeline.
"""

import scrapy


class ProductItem(scrapy.Item):
    """Represents a single price observation collected by a spider."""

    product_name: scrapy.Field = scrapy.Field()
    brand: scrapy.Field = scrapy.Field()
    price: scrapy.Field = scrapy.Field()
    unit: scrapy.Field = scrapy.Field()       # kg, g, ml, L, un
    category: scrapy.Field = scrapy.Field()
    store_name: scrapy.Field = scrapy.Field()
    city: scrapy.Field = scrapy.Field()
    state: scrapy.Field = scrapy.Field()
    collected_at: scrapy.Field = scrapy.Field()
    product_url: scrapy.Field = scrapy.Field()
