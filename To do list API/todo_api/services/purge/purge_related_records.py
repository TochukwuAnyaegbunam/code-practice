from sqlalchemy import delete, or_
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.models.activity_log import ActivityLog
from todo_api.models.notification_delivery import NotificationDelivery
from todo_api.models.notifications import Notification


async def purge_related_records(
    database: AsyncSession,
    resource_type: TrashResourceType,
    resource_id: int,
) -> None:
    field = resource_type.value + "_id"

    for model in (NotificationDelivery, Notification, ActivityLog):
        scope = model.data[field].as_integer() == resource_id

        if model is ActivityLog and resource_type == TrashResourceType.TASK:
            scope = or_(
                scope,
                ActivityLog.task_id == resource_id,
                ActivityLog.data["deleted_task_id"].as_integer() == resource_id,
            )
        elif model is ActivityLog and resource_type == TrashResourceType.LIST:
            scope = or_(scope, ActivityLog.list_id == resource_id)

        await database.execute(
            delete(model).where(scope),
            execution_options={"synchronize_session": False},
        )
