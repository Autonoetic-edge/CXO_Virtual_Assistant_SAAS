"""
Product-related Celery tasks
"""
from app.tasks.celery_app import celery_app
from app.core.database import SessionLocal
from app.models.shop import Shop
from app.models.product import Product, Variant, RawProduct, ProductStatus
from app.services.shopify_client import fetch_all_products
from datetime import datetime
import logging
import asyncio

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3)
def sync_shopify_products(self, shop_id: str):
    """
    Sync products from Shopify

    Args:
        shop_id: Shop UUID
    """
    logger.info(f"Starting product sync for shop {shop_id}")

    db = SessionLocal()
    try:
        # Get shop
        shop = db.query(Shop).filter(Shop.id == shop_id).first()
        if not shop:
            raise ValueError(f"Shop {shop_id} not found")

        # Fetch products from Shopify (run async function in sync context)
        products_data = asyncio.run(
            fetch_all_products(shop.shopify_domain, shop.access_token)
        )

        logger.info(f"Fetched {len(products_data)} products from Shopify")

        # Process each product
        for product_data in products_data:
            # Store raw product
            raw_product = RawProduct(
                shop_id=shop_id,
                external_id=str(product_data.get("id")),
                payload=product_data,
                fetched_at=datetime.utcnow()
            )
            db.add(raw_product)
            db.flush()  # Get raw_product.id

            # Normalize and create product
            product = normalize_shopify_product(product_data, shop_id, str(raw_product.id))
            db.add(product)

        db.commit()

        logger.info(f"Product sync completed for shop {shop_id}")
        return {
            "shop_id": shop_id,
            "products_synced": len(products_data),
            "status": "success"
        }

    except Exception as e:
        logger.error(f"Product sync failed for shop {shop_id}: {e}", exc_info=True)
        db.rollback()
        # Retry with exponential backoff
        raise self.retry(exc=e, countdown=2 ** self.request.retries)

    finally:
        db.close()


def normalize_shopify_product(product_data: dict, shop_id: str, raw_product_id: str) -> Product:
    """
    Normalize Shopify product data into our canonical format

    Args:
        product_data: Raw Shopify product JSON
        shop_id: Shop UUID
        raw_product_id: Raw product UUID

    Returns:
        Product model instance
    """
    # Extract base product info
    product = Product(
        shop_id=shop_id,
        raw_product_id=raw_product_id,
        sku=product_data.get("variants", [{}])[0].get("sku", f"SKU-{product_data['id']}"),
        title=product_data.get("title"),
        brand=product_data.get("vendor"),
        category_id=product_data.get("product_type"),
        status=ProductStatus.DRAFT,
        meta={
            "tags": product_data.get("tags", ""),
            "shopify_id": str(product_data.get("id"))
        }
    )

    # Create variants
    for variant_data in product_data.get("variants", []):
        variant = Variant(
            sku=variant_data.get("sku", f"VAR-{variant_data['id']}"),
            price=float(variant_data.get("price", 0)),
            inventory_qty=variant_data.get("inventory_quantity", 0),
            attributes={
                "option1": variant_data.get("option1"),
                "option2": variant_data.get("option2"),
                "option3": variant_data.get("option3"),
            }
        )
        product.variants.append(variant)

    return product


@celery_app.task(bind=True)
def normalize_product(self, raw_product_id: str):
    """
    Normalize a single raw product

    Args:
        raw_product_id: Raw product UUID
    """
    db = SessionLocal()
    try:
        raw_product = db.query(RawProduct).filter(RawProduct.id == raw_product_id).first()
        if not raw_product:
            raise ValueError(f"Raw product {raw_product_id} not found")

        # Normalize
        product = normalize_shopify_product(
            raw_product.payload,
            str(raw_product.shop_id),
            raw_product_id
        )

        db.add(product)
        db.commit()

        logger.info(f"Normalized product {product.id} from raw product {raw_product_id}")

        return {
            "raw_product_id": raw_product_id,
            "product_id": str(product.id),
            "status": "success"
        }

    except Exception as e:
        logger.error(f"Normalization failed for raw product {raw_product_id}: {e}")
        db.rollback()
        raise

    finally:
        db.close()
