"""
CestaRadar – Database models.

SQLAlchemy ORM models for cities, stores, products, and prices.
"""

from datetime import datetime, date
from typing import Optional

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Date,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Index,
    Text,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class City(Base):
    """Represents a city where prices are tracked."""

    __tablename__ = "cities"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    name: str = Column(String(200), nullable=False)
    state: str = Column(String(2), nullable=False)
    created_at: datetime = Column(DateTime, default=datetime.utcnow)

    stores = relationship("Store", back_populates="city")

    __table_args__ = (
        UniqueConstraint("name", "state", name="uq_city_state"),
    )

    def __repr__(self) -> str:
        return f"<City(id={self.id}, name='{self.name}', state='{self.state}')>"


class Store(Base):
    """Represents a supermarket / store."""

    __tablename__ = "stores"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    name: str = Column(String(300), nullable=False)
    city_id: int = Column(Integer, ForeignKey("cities.id"), nullable=False)
    address: Optional[str] = Column(Text, nullable=True)
    created_at: datetime = Column(DateTime, default=datetime.utcnow)

    city = relationship("City", back_populates="stores")
    prices = relationship("Price", back_populates="store")

    __table_args__ = (
        UniqueConstraint("name", "city_id", name="uq_store_city"),
    )

    def __repr__(self) -> str:
        return f"<Store(id={self.id}, name='{self.name}')>"


class Product(Base):
    """Represents a tracked product from the basic food basket."""

    __tablename__ = "products"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    name: str = Column(String(300), nullable=False, unique=True)
    brand: Optional[str] = Column(String(200), nullable=True)
    category: Optional[str] = Column(String(100), nullable=True)
    unit: Optional[str] = Column(String(50), nullable=True)  # kg, L, un
    created_at: datetime = Column(DateTime, default=datetime.utcnow)

    prices = relationship("Price", back_populates="product")

    def __repr__(self) -> str:
        return f"<Product(id={self.id}, name='{self.name}', brand='{self.brand}')>"


class Price(Base):
    """Represents a collected price observation."""

    __tablename__ = "prices"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    product_id: int = Column(Integer, ForeignKey("products.id"), nullable=False)
    store_id: int = Column(Integer, ForeignKey("stores.id"), nullable=False)
    price: float = Column(Float, nullable=False)
    product_url: Optional[str] = Column(Text, nullable=True)
    collected_at: date = Column(Date, nullable=False, default=date.today)
    created_at: datetime = Column(DateTime, default=datetime.utcnow)

    product = relationship("Product", back_populates="prices")
    store = relationship("Store", back_populates="prices")

    __table_args__ = (
        Index("ix_prices_product_date", "product_id", "collected_at"),
        Index("ix_prices_store_date", "store_id", "collected_at"),
    )

    def __repr__(self) -> str:
        return (
            f"<Price(product_id={self.product_id}, store_id={self.store_id}, "
            f"price={self.price}, date={self.collected_at})>"
        )
