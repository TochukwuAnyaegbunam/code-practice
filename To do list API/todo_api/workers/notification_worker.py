import asyncio
import logging

from todo_api.database import async_engine
from todo_api.services.notifications.delivery_service import deliver_notification
from todo_api.services.notifications.job_service import claim_delivery,retry_delivery
from todo_api.services.users.avatar_cleanup_service import process_avatar_cleanup
from todo_api.services.tasks.attachments.process_attachment_cleanup import process_attachment_cleanup


logger = logging.getLogger(__name__)

async def run_worker() -> None:
    logger.info("Notification worker started")

    try:
        while True:
            try:
                cleaned_avatar = await process_avatar_cleanup()
                cleaned_attachment = await process_attachment_cleanup()  
                claimed_job = await claim_delivery()

                if claimed_job is None:
                    if not (cleaned_avatar or cleaned_attachment):
                        await asyncio.sleep(2)
                    continue

                job_id, lock_token = claimed_job

                try:
                    await deliver_notification(job_id, lock_token)
                except Exception as error:
                    logger.exception(
                        "Delivery attempt failed for job %s",
                        job_id,
                    )

                    await retry_delivery(
                        job_id,
                        lock_token,
                        error,
                    )

            except Exception:
                logger.exception("Notification worker iteration failed")
                await asyncio.sleep(5)

    finally:
        await async_engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    try:
        asyncio.run(run_worker())
    except KeyboardInterrupt:
        logger.info("Notification worker stopped")