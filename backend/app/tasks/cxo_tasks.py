"""
CXO Executive Assistant Celery tasks
"""
from app.tasks.celery_app import celery_app
from app.core.database import SessionLocal
from app.workflows.cxo_workflow import generate_executive_brief
import logging

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=2)
def process_cxo_query_task(self, query: str, user_id: str, context: dict = None):
    """
    Process a CXO executive query

    Args:
        query: Executive query text
        user_id: User UUID
        context: Additional context

    Returns:
        Executive summary with recommendations
    """
    logger.info(f"Processing CXO query for user {user_id}: {query}")

    db = SessionLocal()
    try:
        # Generate executive brief
        result = generate_executive_brief(user_id, db)

        # Add query-specific context
        result["query"] = query
        result["user_id"] = user_id

        logger.info(f"CXO query processed successfully for user {user_id}")

        return result

    except Exception as e:
        logger.error(f"CXO query processing failed: {e}", exc_info=True)
        db.rollback()
        raise self.retry(exc=e, countdown=2 ** self.request.retries)

    finally:
        db.close()
