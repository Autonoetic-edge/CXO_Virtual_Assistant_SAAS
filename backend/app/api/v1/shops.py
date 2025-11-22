"""Shop management endpoints"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.models.shop import Shop
from app.api.dependencies import get_current_user
from pydantic import BaseModel
from typing import Optional
import uuid

router = APIRouter()


class ShopResponse(BaseModel):
    id: str
    shopify_domain: str
    installed_at: str

    class Config:
        from_attributes = True


@router.get("/connect")
def initiate_shopify_oauth(
    current_user: User = Depends(get_current_user)
):
    """Initiate Shopify OAuth flow"""
    # In production, this would redirect to Shopify OAuth
    # For MVP/testing, return mock URL
    return {
        "oauth_url": "https://shopify.com/oauth/authorize?client_id=...",
        "message": "For local development, use POST /shops/callback with mock data"
    }


@router.get("/callback")
def shopify_oauth_callback(
    code: Optional[str] = Query(None),
    shop: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Handle Shopify OAuth callback"""
    if not code or not shop:
        raise HTTPException(status_code=400, detail="Missing code or shop parameter")

    # In production, exchange code for access token
    # For MVP, create shop with mock token

    # Check if shop already exists
    existing_shop = db.query(Shop).filter(Shop.shopify_domain == shop).first()
    if existing_shop:
        return ShopResponse.from_orm(existing_shop)

    # Create new shop
    new_shop = Shop(
        owner_user_id=current_user.id,
        shopify_domain=shop,
        access_token="mock_access_token_for_development"
    )
    db.add(new_shop)
    db.commit()
    db.refresh(new_shop)

    # Trigger product sync task (import here to avoid circular dependency)
    from app.tasks.product_tasks import sync_shopify_products
    sync_shopify_products.delay(str(new_shop.id))

    return ShopResponse.from_orm(new_shop)


@router.get("/{shop_id}", response_model=ShopResponse)
def get_shop(
    shop_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get shop details"""
    shop = db.query(Shop).filter(
        Shop.id == shop_id,
        Shop.owner_user_id == current_user.id
    ).first()

    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")

    return ShopResponse.from_orm(shop)


@router.post("/{shop_id}/sync")
def trigger_product_sync(
    shop_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Trigger full product sync"""
    shop = db.query(Shop).filter(
        Shop.id == shop_id,
        Shop.owner_user_id == current_user.id
    ).first()

    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")

    # Trigger sync task
    from app.tasks.product_tasks import sync_shopify_products
    task = sync_shopify_products.delay(shop_id)

    return {
        "task_id": task.id,
        "status": "queued",
        "message": "Product sync initiated"
    }
