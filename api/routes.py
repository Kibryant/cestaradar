"""
CestaRadar – API routes.

Endpoints:
  GET /prices         – Current prices with optional filters
  GET /products       – All tracked products
  GET /stores         – All stores
  GET /price-history  – Historical data with date range
  GET /analytics/inflation  – Local inflation analysis
  GET /analytics/cheapest   – Cheapest store ranking
  GET /analytics/alerts     – Price increase alerts
"""

import logging
import os
import sys
from datetime import date, timedelta
from typing import Optional, List

from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from database.connection import get_db
from database.models import Product, Store, City, Price

logger = logging.getLogger(__name__)

router = APIRouter()


# ── Response schemas ─────────────────────────────────────────────────────────

class ProductOut(BaseModel):
    id: int
    name: str
    category: Optional[str] = None
    unit: Optional[str] = None

    class Config:
        from_attributes = True


class StoreOut(BaseModel):
    id: int
    name: str
    city: str
    state: str

    class Config:
        from_attributes = True


class PriceOut(BaseModel):
    product_name: str
    price: float
    store_name: str
    city: str
    state: str
    collected_at: date

    class Config:
        from_attributes = True


class PriceHistoryOut(BaseModel):
    product_name: str
    avg_price: float
    min_price: float
    max_price: float
    collected_at: date

    class Config:
        from_attributes = True


class InflationOut(BaseModel):
    month: str
    avg_basket_price: float
    index: float
    variation_pct: Optional[float] = None


class CheapestStoreOut(BaseModel):
    store_name: str
    city: str
    state: str
    avg_price: float


class AlertOut(BaseModel):
    product_name: str
    old_avg: float
    new_avg: float
    change_pct: float


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.get("/products", response_model=List[ProductOut])
def list_products(db: Session = Depends(get_db)):
    """List all tracked products."""
    products = db.query(Product).order_by(Product.name).all()
    return products


@router.get("/stores", response_model=List[StoreOut])
def list_stores(db: Session = Depends(get_db)):
    """List all stores with city info."""
    results = (
        db.query(Store.id, Store.name, City.name.label("city"), City.state)
        .join(City, City.id == Store.city_id)
        .order_by(Store.name)
        .all()
    )
    return [
        StoreOut(id=r.id, name=r.name, city=r.city, state=r.state)
        for r in results
    ]


@router.get("/prices", response_model=List[PriceOut])
def list_prices(
    product: Optional[str] = Query(None, description="Filter by product name"),
    city: Optional[str] = Query(None, description="Filter by city"),
    store: Optional[str] = Query(None, description="Filter by store"),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    """Get current prices with optional filters."""
    query = (
        db.query(
            Product.name.label("product_name"),
            Price.price,
            Store.name.label("store_name"),
            City.name.label("city"),
            City.state,
            Price.collected_at,
        )
        .join(Product, Product.id == Price.product_id)
        .join(Store, Store.id == Price.store_id)
        .join(City, City.id == Store.city_id)
    )

    if product:
        query = query.filter(Product.name.ilike(f"%{product}%"))
    if city:
        query = query.filter(City.name.ilike(f"%{city}%"))
    if store:
        query = query.filter(Store.name.ilike(f"%{store}%"))

    results = query.order_by(Price.collected_at.desc()).limit(limit).all()

    return [
        PriceOut(
            product_name=r.product_name,
            price=r.price,
            store_name=r.store_name,
            city=r.city,
            state=r.state,
            collected_at=r.collected_at,
        )
        for r in results
    ]


@router.get("/price-history", response_model=List[PriceHistoryOut])
def price_history(
    product: Optional[str] = Query(None, description="Filter by product name"),
    days: int = Query(30, ge=1, le=365, description="Number of days"),
    db: Session = Depends(get_db),
):
    """Get historical price data aggregated by day."""
    start_date = date.today() - timedelta(days=days)

    query = (
        db.query(
            Product.name.label("product_name"),
            func.avg(Price.price).label("avg_price"),
            func.min(Price.price).label("min_price"),
            func.max(Price.price).label("max_price"),
            Price.collected_at,
        )
        .join(Product, Product.id == Price.product_id)
        .filter(Price.collected_at >= start_date)
    )

    if product:
        query = query.filter(Product.name.ilike(f"%{product}%"))

    results = (
        query.group_by(Product.name, Price.collected_at)
        .order_by(Price.collected_at)
        .all()
    )

    return [
        PriceHistoryOut(
            product_name=r.product_name,
            avg_price=round(r.avg_price, 2),
            min_price=round(r.min_price, 2),
            max_price=round(r.max_price, 2),
            collected_at=r.collected_at,
        )
        for r in results
    ]


@router.get("/analytics/inflation", response_model=List[InflationOut])
def inflation_analysis(
    days: int = Query(90, ge=7, le=365),
    db: Session = Depends(get_db),
):
    """Calculate local inflation index based on average basket price."""
    start_date = date.today() - timedelta(days=days)

    query = (
        db.query(
            func.date_trunc("month", Price.collected_at).label("month"),
            func.avg(Price.price).label("avg_basket_price"),
        )
        .filter(Price.collected_at >= start_date)
        .group_by(func.date_trunc("month", Price.collected_at))
        .order_by(func.date_trunc("month", Price.collected_at))
    )

    results = query.all()
    if not results:
        return []

    base_price = results[0].avg_basket_price
    output: List[InflationOut] = []
    prev_price = None

    for r in results:
        index = round(r.avg_basket_price / base_price * 100, 2)
        variation = None
        if prev_price:
            variation = round((r.avg_basket_price - prev_price) / prev_price * 100, 2)
        prev_price = r.avg_basket_price

        output.append(
            InflationOut(
                month=r.month.strftime("%Y-%m"),
                avg_basket_price=round(r.avg_basket_price, 2),
                index=index,
                variation_pct=variation,
            )
        )

    return output


@router.get("/analytics/cheapest", response_model=List[CheapestStoreOut])
def cheapest_stores_endpoint(
    top: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    """Rank stores by average basket price (cheapest first)."""
    # Get latest date
    latest = db.query(func.max(Price.collected_at)).scalar()
    if not latest:
        return []

    results = (
        db.query(
            Store.name.label("store_name"),
            City.name.label("city"),
            City.state,
            func.avg(Price.price).label("avg_price"),
        )
        .join(Store, Store.id == Price.store_id)
        .join(City, City.id == Store.city_id)
        .filter(Price.collected_at == latest)
        .group_by(Store.name, City.name, City.state)
        .order_by(func.avg(Price.price))
        .limit(top)
        .all()
    )

    return [
        CheapestStoreOut(
            store_name=r.store_name,
            city=r.city,
            state=r.state,
            avg_price=round(r.avg_price, 2),
        )
        for r in results
    ]


@router.get("/analytics/alerts", response_model=List[AlertOut])
def price_alerts_endpoint(
    threshold: float = Query(10.0, description="Minimum % change to trigger alert"),
    db: Session = Depends(get_db),
):
    """Detect products with significant price changes week-over-week."""
    today = date.today()
    one_week = today - timedelta(days=7)
    two_weeks = today - timedelta(days=14)

    # This week average
    recent = (
        db.query(
            Product.name.label("product_name"),
            func.avg(Price.price).label("avg_price"),
        )
        .join(Product, Product.id == Price.product_id)
        .filter(Price.collected_at >= one_week)
        .group_by(Product.name)
        .all()
    )

    # Previous week average
    previous = (
        db.query(
            Product.name.label("product_name"),
            func.avg(Price.price).label("avg_price"),
        )
        .join(Product, Product.id == Price.product_id)
        .filter(Price.collected_at >= two_weeks, Price.collected_at < one_week)
        .group_by(Product.name)
        .all()
    )

    recent_map = {r.product_name: r.avg_price for r in recent}
    previous_map = {r.product_name: r.avg_price for r in previous}

    alerts: List[AlertOut] = []
    for product_name, new_avg in recent_map.items():
        old_avg = previous_map.get(product_name)
        if old_avg and old_avg > 0:
            change_pct = round((new_avg - old_avg) / old_avg * 100, 2)
            if abs(change_pct) >= threshold:
                alerts.append(
                    AlertOut(
                        product_name=product_name,
                        old_avg=round(old_avg, 2),
                        new_avg=round(new_avg, 2),
                        change_pct=change_pct,
                    )
                )

    alerts.sort(key=lambda a: a.change_pct, reverse=True)
    return alerts
