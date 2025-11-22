"""Product management endpoints"""
from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.orm import Session
from sqlalchemy import or_
from app.core.database import get_db
from app.models.user import User
from app.models.shop import Shop
from app.models.product import Product
from app.schemas.product import Product as ProductSchema, ProductListResponse
from app.api.dependencies import get_current_user
from typing import Optional

router = APIRouter()


@router.get("", response_model=ProductListResponse)
def list_products(
    shop_id: str = Path(...),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    q: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List products for a shop with pagination and search"""
    # Verify shop access
    shop = db.query(Shop).filter(
        Shop.id == shop_id,
        Shop.owner_user_id == current_user.id
    ).first()

    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")

    # Build query
    query = db.query(Product).filter(Product.shop_id == shop_id)

    # Apply search filter
    if q:
        query = query.filter(
            or_(
                Product.sku.ilike(f"%{q}%"),
                Product.title.ilike(f"%{q}%"),
                Product.brand.ilike(f"%{q}%")
            )
        )

    # Get total count
    total = query.count()

    # Apply pagination
    offset = (page - 1) * limit
    products = query.offset(offset).limit(limit).all()

    return ProductListResponse(
        data=products,
        total=total,
        page=page,
        limit=limit
    )


@router.get("/{product_id}", response_model=ProductSchema)
def get_product(
    shop_id: str = Path(...),
    product_id: str = Path(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get product details"""
    # Verify shop access
    shop = db.query(Shop).filter(
        Shop.id == shop_id,
        Shop.owner_user_id == current_user.id
    ).first()

    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")

    # Get product
    product = db.query(Product).filter(
        Product.id == product_id,
        Product.shop_id == shop_id
    ).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    return product


@router.post("/{product_id}/enrich")
def enrich_product(
    shop_id: str = Path(...),
    product_id: str = Path(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Trigger AI enrichment for a product"""
    # Verify access
    shop = db.query(Shop).filter(
        Shop.id == shop_id,
        Shop.owner_user_id == current_user.id
    ).first()

    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")

    product = db.query(Product).filter(
        Product.id == product_id,
        Product.shop_id == shop_id
    ).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Trigger enrichment task
    from app.tasks.enrichment_tasks import enrich_product_task
    task = enrich_product_task.delay(product_id)

    return {
        "task_id": task.id,
        "status": "queued",
        "message": "Product enrichment initiated"
    }


@router.post("/bulk-enrich")
def bulk_enrich_products(
    shop_id: str = Path(...),
    product_ids: list[str],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Trigger bulk AI enrichment"""
    # Verify shop access
    shop = db.query(Shop).filter(
        Shop.id == shop_id,
        Shop.owner_user_id == current_user.id
    ).first()

    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")

    # Trigger enrichment tasks
    from app.tasks.enrichment_tasks import enrich_product_task
    task_ids = []

    for product_id in product_ids:
        product = db.query(Product).filter(
            Product.id == product_id,
            Product.shop_id == shop_id
        ).first()

        if product:
            task = enrich_product_task.delay(product_id)
            task_ids.append(task.id)

    return {
        "task_ids": task_ids,
        "count": len(task_ids),
        "status": "queued",
        "message": f"Bulk enrichment initiated for {len(task_ids)} products"
    }
