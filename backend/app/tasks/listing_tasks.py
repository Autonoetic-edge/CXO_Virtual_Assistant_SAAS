"""
Listing generation Celery tasks
"""
from app.tasks.celery_app import celery_app
from app.core.database import SessionLocal
from app.models.listing_output import ListingOutput, OutputStatus, Marketplace, OutputFormat
from app.models.product import Product
from app.models.ai_output import AIOutput
from app.services.storage import get_storage_service
import pandas as pd
import io
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3)
def generate_listing_file_task(self, listing_id: str, product_ids: list):
    """
    Generate marketplace listing file (CSV/XLSX)

    Args:
        listing_id: ListingOutput UUID
        product_ids: List of product UUIDs to include
    """
    logger.info(f"Generating listing file {listing_id} for {len(product_ids)} products")

    db = SessionLocal()
    storage = get_storage_service()

    try:
        # Get listing output record
        listing = db.query(ListingOutput).filter(ListingOutput.id == listing_id).first()
        if not listing:
            raise ValueError(f"Listing {listing_id} not found")

        # Fetch products and their AI outputs
        products = db.query(Product).filter(Product.id.in_(product_ids)).all()

        # Build data for template
        rows = []
        for product in products:
            # Get latest AI output
            ai_output = (
                db.query(AIOutput)
                .filter(AIOutput.product_id == product.id)
                .order_by(AIOutput.created_at.desc())
                .first()
            )

            if not ai_output:
                logger.warning(f"No AI output found for product {product.id}, skipping")
                continue

            content = ai_output.content

            # Build row based on marketplace template
            row = build_marketplace_row(
                product=product,
                ai_content=content,
                marketplace=listing.marketplace
            )
            rows.append(row)

        # Create DataFrame
        df = pd.DataFrame(rows)

        # Generate file
        if listing.format == OutputFormat.CSV:
            file_data = df.to_csv(index=False).encode('utf-8')
            file_extension = "csv"
            content_type = "text/csv"
        else:  # XLSX
            buffer = io.BytesIO()
            df.to_excel(buffer, index=False, engine='openpyxl')
            file_data = buffer.getvalue()
            file_extension = "xlsx"
            content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

        # Upload to storage
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        s3_key = f"listings/{listing.shop_id}/{timestamp}_{listing.marketplace.value}.{file_extension}"

        success = storage.upload_file(file_data, s3_key, content_type)

        if not success:
            raise Exception("Failed to upload file to storage")

        # Update listing record
        listing.s3_key = s3_key
        listing.file_size = len(file_data)
        listing.status = OutputStatus.READY
        listing.meta["generated_at"] = datetime.utcnow().isoformat()
        listing.meta["row_count"] = len(rows)

        db.commit()

        logger.info(f"Listing file {listing_id} generated successfully: {s3_key}")

        return {
            "listing_id": listing_id,
            "s3_key": s3_key,
            "file_size": len(file_data),
            "row_count": len(rows),
            "status": "success"
        }

    except Exception as e:
        logger.error(f"Listing generation failed for {listing_id}: {e}", exc_info=True)

        # Update listing status to failed
        if listing:
            listing.status = OutputStatus.FAILED
            listing.error_message = str(e)
            db.commit()

        db.rollback()
        raise self.retry(exc=e, countdown=2 ** self.request.retries)

    finally:
        db.close()


def build_marketplace_row(product: Product, ai_content: dict, marketplace: Marketplace) -> dict:
    """
    Build a row for marketplace template

    Args:
        product: Product model
        ai_content: AI-generated content
        marketplace: Target marketplace

    Returns:
        Dictionary with marketplace template fields
    """
    # Amazon template
    if marketplace == Marketplace.AMAZON:
        bullets = ai_content.get("bullets", [])
        row = {
            "SKU": product.sku,
            "Product Title": ai_content.get("title", ""),
            "Brand Name": product.brand or "",
            "Product Description": ai_content.get("description", ""),
            "Bullet Point 1": bullets[0] if len(bullets) > 0 else "",
            "Bullet Point 2": bullets[1] if len(bullets) > 1 else "",
            "Bullet Point 3": bullets[2] if len(bullets) > 2 else "",
            "Bullet Point 4": bullets[3] if len(bullets) > 3 else "",
            "Bullet Point 5": bullets[4] if len(bullets) > 4 else "",
            "Main Image URL": "",
            "Price": product.variants[0].price if product.variants else 0,
            "Quantity": product.variants[0].inventory_qty if product.variants else 0,
            "Product Type": product.category_id or "",
        }

    # Flipkart template
    elif marketplace == Marketplace.FLIPKART:
        bullets = ai_content.get("bullets", [])
        row = {
            "SKU": product.sku,
            "Product Name": ai_content.get("title", ""),
            "Brand": product.brand or "",
            "Description": ai_content.get("description", ""),
            "Key Features": "; ".join(bullets),
            "MRP": product.variants[0].price if product.variants else 0,
            "Stock": product.variants[0].inventory_qty if product.variants else 0,
            "Category": product.category_id or "",
        }

    else:
        raise ValueError(f"Unsupported marketplace: {marketplace}")

    return row
