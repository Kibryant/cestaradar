#!/usr/bin/env python3
"""
CestaRadar – Run data pipeline script.

Usage:
    python scripts/run_pipeline.py
"""

import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from data_pipeline.transform_data import run_transformations

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    logger.info("Running CestaRadar data pipeline …")

    results = run_transformations()

    if not results:
        logger.warning("No results generated. Is the database populated?")
        return

    for name, df in results.items():
        logger.info("  ✓ %s: %d rows", name, len(df))
        print(f"\n{'='*60}")
        print(f"  {name.upper()}")
        print(f"{'='*60}")
        print(df.head(15).to_string(index=False))

    logger.info("Pipeline complete ✓")


if __name__ == "__main__":
    main()
