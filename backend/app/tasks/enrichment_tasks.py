"""
AI Enrichment Celery tasks
"""
from app.tasks.celery_app import celery_app
from app.core.database import SessionLocal
from app.workflows.enrichment_workflow import EnrichmentWorkflow
import logging

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3)
def enrich_product_task(self, product_id: str):
    """
    Enrich a product using AI workflow

    Args:
        product_id: Product UUID
    """
    logger.info(f"Starting enrichment for product {product_id}")

    db = SessionLocal()
    try:
        workflow = EnrichmentWorkflow(db)
        result = workflow.run(product_id)

        logger.info(f"Enrichment completed for product {product_id}")

        return result

    except Exception as e:
        logger.error(f"Enrichment failed for product {product_id}: {e}", exc_info=True)
        db.rollback()
        # Retry with exponential backoff
        raise self.retry(exc=e, countdown=2 ** self.request.retries)

    finally:
        db.close()


@celery_app.task
def bulk_enrich_products_task(product_ids: list):
    """
    Enrich multiple products in batch

    Args:
        product_ids: List of product UUIDs
    """
    logger.info(f"Starting bulk enrichment for {len(product_ids)} products")

    results = []
    for product_id in product_ids:
        # Queue individual enrichment tasks
        task = enrich_product_task.delay(product_id)
        results.append({"product_id": product_id, "task_id": task.id})

    return {
        "total": len(product_ids),
        "tasks": results,
        "status": "queued"
    }
