import asyncio

from backend.celery_app import celery
from backend.db.database import init_db
from backend.services.indexer_service import IndexerService


@celery.task(name="backend.tasks.indexer.sync_events")
def sync_events():
    """Celery task entry point. Runs the async indexer in a fresh event loop."""
    async def _run():
        await init_db()
        return await IndexerService.sync()

    try:
        return asyncio.run(_run())
    except Exception as exc:
        # Celery beat will retry on the next interval
        return {"status": "error", "error": str(exc)}