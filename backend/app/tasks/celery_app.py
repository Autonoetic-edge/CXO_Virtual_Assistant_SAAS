"""
Celery application configuration
"""
from celery import Celery
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

# Create Celery app
celery_app = Celery(
    "autolist_ai",
    broker=settings.CELERY_BROKER,
    backend=settings.CELERY_BACKEND
)

# Configure Celery
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_always_eager=settings.CELERY_TASK_ALWAYS_EAGER,
)

# Auto-discover tasks
celery_app.autodiscover_tasks([
    'app.tasks.product_tasks',
    'app.tasks.enrichment_tasks',
    'app.tasks.listing_tasks',
    'app.tasks.cxo_tasks',
])

logger.info("Celery app configured successfully")
