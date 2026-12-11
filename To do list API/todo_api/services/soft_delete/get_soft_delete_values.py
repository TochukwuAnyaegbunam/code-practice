from datetime import datetime, timezone
from uuid import uuid4

from todo_api.config import settings


def get_soft_delete_values(
    actor_id: int | None,
) -> dict[str, int | str | None]:
    if actor_id is not None and (
        type(actor_id) is not int or actor_id <= 0
    ):
        raise ValueError("Actor ID must be a positive integer")

    deleted_at = int(datetime.now(timezone.utc).timestamp())

    retention_seconds = (
        settings.soft_delete_retention_days * 24 * 60 * 60
    )

    return {
        "deleted_at": deleted_at,
        "purge_after": deleted_at + retention_seconds,
        "deleted_by_id": actor_id,
        "deletion_batch_id": uuid4().hex,
    }