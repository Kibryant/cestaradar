#!/usr/bin/env python3
"""
CestaRadar – Run scraper script.

Usage:
    # Run demo spider (generates sample data)
    python scripts/run_scraper.py --days 30

    # Run a specific spider
    python scripts/run_scraper.py --spider carrefour

    # Run all real spiders
    python scripts/run_scraper.py --all

    # List available spiders
    python scripts/run_scraper.py --list
"""

import argparse
import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

from database.init_db import init_database

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)

# All available real spiders (excluding demo)
REAL_SPIDERS = ["carrefour", "paodeacucar", "extra", "assai"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run CestaRadar price scrapers")
    parser.add_argument(
        "--spider",
        type=str,
        default=None,
        help="Name of a specific spider to run (e.g. carrefour, paodeacucar, extra, assai)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run all real supermarket spiders",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=30,
        help="Number of historical days to generate (demo mode only)",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all available spiders",
    )
    args = parser.parse_args()

    # List spiders
    if args.list:
        print("Available spiders:")
        print("  cestabasica  – Demo data generator")
        for name in REAL_SPIDERS:
            print(f"  {name:14s} – Real scraper")
        return

    # Ensure database is initialised
    logger.info("Initialising database …")
    init_database()

    # Configure Scrapy
    os.environ.setdefault("SCRAPY_SETTINGS_MODULE", "scraper.settings")
    settings = get_project_settings()
    settings.setmodule("scraper.settings")

    process = CrawlerProcess(settings)

    if args.all:
        # Run all real spiders
        for spider_name in REAL_SPIDERS:
            logger.info("Queuing spider: %s", spider_name)
            process.crawl(spider_name)
    elif args.spider:
        # Run a specific spider
        logger.info("Running spider: %s", args.spider)
        process.crawl(args.spider)
    else:
        # Default: run demo spider
        logger.info("Running demo spider (days=%d) …", args.days)
        process.crawl("cestabasica", days=args.days)

    process.start()
    logger.info("Scraper(s) finished ✓")


if __name__ == "__main__":
    main()
