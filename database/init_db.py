"""
CestaRadar – Database initialisation script.

Creates all tables and seeds initial reference data (products, cities, stores).
"""

import logging
import sys
import os

# Allow running from project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from database.connection import engine, SessionLocal
from database.models import Base, City, Store, Product

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# ── Seed data ────────────────────────────────────────────────────────────────

PRODUCTS = [
    {"name": "Arroz (5kg)", "category": "Grãos", "unit": "kg"},
    {"name": "Feijão Carioca (1kg)", "category": "Grãos", "unit": "kg"},
    {"name": "Óleo de Soja (900ml)", "category": "Óleos", "unit": "ml"},
    {"name": "Açúcar Cristal (1kg)", "category": "Doces", "unit": "kg"},
    {"name": "Café em Pó (500g)", "category": "Bebidas", "unit": "g"},
    {"name": "Leite Integral (1L)", "category": "Laticínios", "unit": "L"},
    {"name": "Farinha de Trigo (1kg)", "category": "Farinhas", "unit": "kg"},
    {"name": "Macarrão Espaguete (500g)", "category": "Massas", "unit": "g"},
    {"name": "Sal Refinado (1kg)", "category": "Temperos", "unit": "kg"},
    {"name": "Manteiga (200g)", "category": "Laticínios", "unit": "g"},
    {"name": "Pão Francês (kg)", "category": "Padaria", "unit": "kg"},
    {"name": "Carne Bovina (kg)", "category": "Carnes", "unit": "kg"},
]

CITIES = [
    {"name": "São Paulo", "state": "SP"},
    {"name": "Rio de Janeiro", "state": "RJ"},
    {"name": "Belo Horizonte", "state": "MG"},
    {"name": "Curitiba", "state": "PR"},
    {"name": "Porto Alegre", "state": "RS"},
    {"name": "Salvador", "state": "BA"},
    {"name": "Recife", "state": "PE"},
    {"name": "Brasília", "state": "DF"},
    {"name": "Fortaleza", "state": "CE"},
    {"name": "Manaus", "state": "AM"},
]

STORES = [
    {"name": "Supermercado Extra", "city": "São Paulo", "state": "SP"},
    {"name": "Carrefour", "city": "São Paulo", "state": "SP"},
    {"name": "Pão de Açúcar", "city": "São Paulo", "state": "SP"},
    {"name": "Supermercado Guanabara", "city": "Rio de Janeiro", "state": "RJ"},
    {"name": "Supermercado Mundial", "city": "Rio de Janeiro", "state": "RJ"},
    {"name": "Supermercado BH", "city": "Belo Horizonte", "state": "MG"},
    {"name": "Supermercado Condor", "city": "Curitiba", "state": "PR"},
    {"name": "Supermercado Zaffari", "city": "Porto Alegre", "state": "RS"},
    {"name": "Supermercado Bom Preço", "city": "Salvador", "state": "BA"},
    {"name": "Supermercado Atacadão", "city": "Brasília", "state": "DF"},
]


def init_database() -> None:
    """Create tables and seed initial reference data."""
    logger.info("Creating database tables …")
    Base.metadata.create_all(bind=engine)
    logger.info("Tables created successfully.")

    session = SessionLocal()
    try:
        # Seed products
        if session.query(Product).count() == 0:
            for p in PRODUCTS:
                session.add(Product(**p))
            session.commit()
            logger.info("Seeded %d products.", len(PRODUCTS))

        # Seed cities
        if session.query(City).count() == 0:
            for c in CITIES:
                session.add(City(**c))
            session.commit()
            logger.info("Seeded %d cities.", len(CITIES))

        # Seed stores
        if session.query(Store).count() == 0:
            for s in STORES:
                city = (
                    session.query(City)
                    .filter_by(name=s["city"], state=s["state"])
                    .first()
                )
                if city:
                    session.add(
                        Store(name=s["name"], city_id=city.id)
                    )
            session.commit()
            logger.info("Seeded %d stores.", len(STORES))

        logger.info("Database initialisation complete ✓")
    except Exception:
        session.rollback()
        logger.exception("Error during seeding.")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    init_database()
