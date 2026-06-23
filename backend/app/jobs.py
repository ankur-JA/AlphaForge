import asyncio
import logging
from datetime import UTC, date, datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.integrations.groww import GrowwClient
from app.models import BrokerSnapshot

logger = logging.getLogger(__name__)


async def sync_broker_snapshot(session: AsyncSession) -> None:
    settings = get_settings()
    async with GrowwClient(settings) as groww:
        holdings, positions, orders, funds, transactions = await asyncio.gather(
            groww.holdings(),
            groww.positions(),
            groww.orders(),
            groww.funds(),
            groww.transactions(date.today() - timedelta(days=30), date.today()),
        )
    now = datetime.now(UTC)
    session.add_all(
        BrokerSnapshot(kind=kind, payload=payload, as_of=now)
        for kind, payload in {
            "holdings": holdings,
            "positions": positions,
            "orders": orders,
            "funds": funds,
            "transactions": transactions,
        }.items()
    )
    await session.commit()
    logger.info("broker_snapshot_synced", extra={"request_id": "scheduler"})


def create_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="Asia/Kolkata")
    # Jobs call application service wrappers in deployment. Times avoid NSE opening auction.
    scheduler.add_job(lambda: logger.info("daily_pipeline_due"), "cron", hour=18, minute=0)
    scheduler.add_job(lambda: logger.info("weekly_report_due"), "cron", day_of_week="sat", hour=9)
    scheduler.add_job(lambda: logger.info("monthly_sip_due"), "cron", day=5, hour=10)
    return scheduler
