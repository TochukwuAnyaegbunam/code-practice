from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.models.task_label import TaskLabel
from todo_api.models.user import User
from todo_api.schemas.trash import RestoreCounts, RestoreResponse
from todo_api.services.notifications.reminder_service import sync_task_reminders
from todo_api.services.notifications.task_event_service import queue_assignment_notification
from todo_api.services.soft_delete.get_restore_values import get_restore_values
from todo_api.services.tasks.labels.remove_out_of_scope_labels import remove_out_of_scope_labels
from todo_api.services.transactions import commit_changes

from .exceptions import TrashRetentionExpiredError
from .get_restore_targets import get_restore_targets
from .lock_trashed_resource import lock_trashed_resource
from .position_restored_tasks import position_restored_tasks
from .record_restoration import record_restoration
from .validate_restore_parents import validate_restore_parents
from .validate_restored_assignees import validate_restored_assignees
from .validate_restored_attachments import validate_restored_attachments


async def restore_resource(
    database: AsyncSession,
    resource_type: TrashResourceType,
    resource_id: int,
    current_user: User,
    *,
    fallback_assignee_id: int | None = None,
) -> RestoreResponse:
    try:
        resource = await lock_trashed_resource(
            database, resource_type, resource_id, current_user,
        )
        targets = await get_restore_targets(database, resource_type, resource)
        now = int(datetime.now(timezone.utc).timestamp())
        snapshots = {}
        fields = (
            "deleted_at", "purge_after", "deletion_batch_id",
            "owner_id", "user_id", "team_id", "list_id", "parent_task_id", "position",
        )
        for kind, resources in targets.items():
            for item in resources:
                if item.purge_after <= now:
                    raise TrashRetentionExpiredError()
                snapshots[(kind, item.id)] = {
                    field: getattr(item, field)
                    for field in fields if hasattr(item, field)
                }

        await validate_restore_parents(
            database, resource_type, resource, targets, current_user,
        )
        tasks = targets[TrashResourceType.TASK]
        await position_restored_tasks(database, tasks)

        for resources in targets.values():
            for item in resources:
                for field, value in get_restore_values().items():
                    setattr(item, field, value)
                if hasattr(item, "version"):
                    item.version += 1
                if hasattr(item, "schedule_version"):
                    item.schedule_version += 1
                if hasattr(item, "updated_at"):
                    item.updated_at = now

        await database.flush()
        await validate_restored_assignees(database, tasks, fallback_assignee_id)
        await database.flush()
        await validate_restored_attachments(
            database, targets[TrashResourceType.ATTACHMENT],
        )

        for task in tasks:
            before_labels = set((await database.scalars(
                select(TaskLabel.label_id).where(TaskLabel.task_id == task.id)
            )).all())
            await remove_out_of_scope_labels(database, task)
            after_labels = set((await database.scalars(
                select(TaskLabel.label_id).where(TaskLabel.task_id == task.id)
            )).all())
            snapshots[(TrashResourceType.TASK, task.id)]["removed_label_ids"] = sorted(
                before_labels - after_labels
            )

        for kind, resources in targets.items():
            for item in resources:
                await record_restoration(
                    database, kind, item, current_user.id, snapshots[(kind, item.id)],
                )

        for task in tasks:
            await sync_task_reminders(database, task)
            if snapshots[(TrashResourceType.TASK, task.id)]["user_id"] != task.user_id:
                await queue_assignment_notification(
                    database, task, current_user.id, ["user_id"],
                )

        response = RestoreResponse(
            resource_type=resource_type,
            resource_id=resource_id,
            restored=RestoreCounts(**{
                kind.value + "s": len(resources)
                for kind, resources in targets.items()
            }),
        )
        await commit_changes(database)
        return response

    except BaseException:
        await database.rollback()
        raise
