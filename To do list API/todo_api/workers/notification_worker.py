import asyncio
import logging

from todo_api.database import async_engine
from todo_api.config import settings
from todo_api.services.purge.process_retention_purge import process_retention_purge
from todo_api.services.invitations.claim_invitation_delivery import (
    claim_invitation_delivery,
)
from todo_api.services.invitations.deliver_invitation import (
    deliver_invitation,
)
from todo_api.services.invitations.retry_invitation_delivery import (
    retry_invitation_delivery,
)
from todo_api.services.notifications.delivery_service import (
    deliver_notification,
)
from todo_api.services.notifications.job_service import (
    claim_delivery,
    retry_delivery,
)
from todo_api.services.tasks.attachments.process_attachment_cleanup import (
    process_attachment_cleanup,
)
from todo_api.services.users.avatar_cleanup_service import (
    process_avatar_cleanup,
)


logger = logging.getLogger(__name__)


async def run_worker() -> None:
    logger.info("Notification worker started")
    worker_clock = asyncio.get_running_loop()
    next_purge_check = 0.0

    try:
        while True:
            try:
                cleaned_avatar = await process_avatar_cleanup()
                cleaned_attachment = await process_attachment_cleanup()

                purged = 0
                if worker_clock.time() >= next_purge_check:
                    try:
                        for _ in range(settings.retention_purge_batch_size):
                            if not await process_retention_purge():
                                break
                            purged += 1
                    except Exception:
                        logger.exception("Retention purge failed; it will be retried")

                    next_purge_check = worker_clock.time()
                    if purged < settings.retention_purge_batch_size:
                        next_purge_check += settings.retention_purge_interval_seconds
                    if purged:
                        logger.info("Permanently purged %s expired resource(s)", purged)

                claimed_job = await claim_delivery()

                if claimed_job is not None:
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

                claimed_invitation = await claim_invitation_delivery()

                if claimed_invitation is not None:
                    job_id, lock_token = claimed_invitation

                    try:
                        await deliver_invitation(job_id, lock_token)

                    except Exception as error:
                        logger.exception(
                            "Invitation delivery failed for job %s",
                            job_id,
                        )

                        await retry_invitation_delivery(
                            job_id,
                            lock_token,
                            error,
                        )

                if (
                    claimed_job is None
                    and claimed_invitation is None
                    and not cleaned_avatar
                    and not cleaned_attachment
                    and purged == 0
                ):
                    await asyncio.sleep(2)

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
