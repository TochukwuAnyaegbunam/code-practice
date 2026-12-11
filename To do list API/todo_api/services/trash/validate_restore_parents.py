from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.models.task import Tasks
from todo_api.models.task_list import TaskList
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.services.soft_delete.list_is_live import list_is_live
from todo_api.services.soft_delete.task_is_live import task_is_live
from todo_api.services.tasks.permissions import task_management_filter, task_visibility_filter

from .exceptions import TrashConflictError, TrashPermissionError


async def validate_restore_parents(
    database: AsyncSession,
    resource_type: TrashResourceType,
    resource: Any,
    targets: dict[TrashResourceType, list[Any]],
    current_user: User,
) -> None:
    team_ids = {item.id for item in targets[TrashResourceType.TEAM]}
    lists = {item.id: item for item in targets[TrashResourceType.LIST]}
    tasks = {item.id: item for item in targets[TrashResourceType.TASK]}

    for task_list in lists.values():
        if task_list.team_id is not None and task_list.team_id not in team_ids:
            live_team = await database.scalar(
                select(Team.id).where(
                    Team.id == task_list.team_id, Team.deleted_at.is_(None),
                )
            )
            if live_team is None:
                raise TrashConflictError("Restore the team before restoring its list.")

    for task in sorted(tasks.values(), key=lambda item: (item.parent_task_id is not None, item.id)):
        if task.parent_task_id is not None:
            parent = tasks.get(task.parent_task_id)
            if parent is None:
                parent = await database.scalar(
                    select(Tasks).where(
                        Tasks.id == task.parent_task_id, task_is_live(),
                    ).execution_options(populate_existing=True)
                )
            if parent is None or parent.parent_task_id is not None:
                raise TrashConflictError("Restore the parent task first.")

            if resource_type == TrashResourceType.TASK and task.id == resource.id:
                allowed = await database.scalar(
                    select(Tasks.id).where(
                        Tasks.id == parent.id,
                        task_visibility_filter(current_user),
                        task_management_filter(current_user),
                    )
                )
                if allowed is None:
                    raise TrashPermissionError()

            task.list_id = parent.list_id
            task.team_id = parent.team_id
            task.owner_id = parent.owner_id

        if task.list_id is not None:
            task_list = lists.get(task.list_id)
            if task_list is None:
                task_list = await database.scalar(
                    select(TaskList).where(
                        TaskList.id == task.list_id, list_is_live(),
                    ).execution_options(populate_existing=True)
                )
            if task_list is None:
                raise TrashConflictError("Restore the list before restoring its tasks.")
            if (
                resource_type == TrashResourceType.TASK
                and task.id == resource.id
                and task_list.archived_at is not None
            ):
                raise TrashConflictError("Unarchive the list before restoring this task.")

            task.team_id = task_list.team_id
            if task_list.team_id is None:
                task.owner_id = task_list.owner_id

        if task.team_id is not None and task.team_id not in team_ids:
            live_team = await database.scalar(
                select(Team.id).where(Team.id == task.team_id, Team.deleted_at.is_(None))
            )
            if live_team is None:
                raise TrashConflictError("Restore the team before restoring its tasks.")

    for kind in (TrashResourceType.COMMENT, TrashResourceType.ATTACHMENT):
        for item in targets[kind]:
            parent = tasks.get(item.task_id)
            if parent is None:
                parent = await database.scalar(
                    select(Tasks).where(
                        Tasks.id == item.task_id, task_is_live(),
                    ).execution_options(populate_existing=True)
                )
            if parent is None:
                raise TrashConflictError("Restore the task before restoring its contents.")
            if resource_type == kind and parent.list_id is not None:
                task_list = await database.scalar(
                    select(TaskList).where(
                        TaskList.id == parent.list_id, list_is_live(),
                    ).execution_options(populate_existing=True)
                )
                if task_list is None or task_list.archived_at is not None:
                    raise TrashConflictError("The task must belong to an active, unarchived list.")
