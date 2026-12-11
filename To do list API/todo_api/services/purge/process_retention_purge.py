from datetime import datetime, timezone

from sqlalchemy import delete, select, update

from todo_api.database import async_session_factory
from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.models.task_attachment import TaskAttachment
from todo_api.services.tasks.attachments.queue_attachment_cleanup import (
    queue_attachment_cleanup,
)
from todo_api.services.trash.resource_models import RESOURCE_MODELS

from .pick_retention_candidate import pick_retention_candidate
from .purge_container_relations import purge_container_relations
from .purge_related_records import purge_related_records
from .record_retention_purge import record_retention_purge
from .require_retention_schema import require_retention_schema
from .retention_purge_filter import retention_purge_filter


async def process_retention_purge() -> bool:
    now = int(datetime.now(timezone.utc).timestamp())

    async with async_session_factory() as database:
        try:
            await require_retention_schema(database)
            candidate = await pick_retention_candidate(database, now)
            if candidate is None:
                await database.rollback()
                return False

            kind, resource = candidate
            model = RESOURCE_MODELS[kind]
            guards = [
                model.id == resource.id,
                model.deleted_at == resource.deleted_at,
                model.purge_after == resource.purge_after,
                model.deletion_batch_id == resource.deletion_batch_id,
                retention_purge_filter(kind, now),
            ]
            values = {"deleted_at": model.deleted_at}
            if hasattr(model, "updated_at"):
                values["updated_at"] = model.updated_at

            claimed_id = await database.scalar(
                update(model)
                .where(*guards)
                .values(**values)
                .returning(model.id),
                execution_options={"synchronize_session": False},
            )
            if claimed_id is None:
                await database.rollback()
                return False

            await database.refresh(resource)
            await record_retention_purge(database, kind, resource, now)

            if kind == TrashResourceType.ATTACHMENT:
                await queue_attachment_cleanup(
                    database,
                    select(TaskAttachment.storage_key).where(
                        TaskAttachment.id == resource.id,
                    ),
                )

            await purge_container_relations(database, kind, resource, now)
            await purge_related_records(database, kind, resource.id)

            removed_id = await database.scalar(
                delete(model).where(*guards).returning(model.id),
                execution_options={"synchronize_session": False},
            )
            if removed_id is None:
                raise RuntimeError("The retention purge target changed")

            await database.commit()
            return True

        except BaseException:
            await database.rollback()
            raise
