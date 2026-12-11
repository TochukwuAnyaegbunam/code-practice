from datetime import datetime, timezone

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from todo_api.models.label import Label
from todo_api.models.task import Tasks
from todo_api.models.task_label import TaskLabel
from todo_api.models.user import User
from todo_api.schemas.lists.list_export_query import ListExportQuery
from todo_api.services.lists.permissions import get_visible_list
from todo_api.services.tasks.permissions import task_visibility_filter

from .export_task_row import ExportTaskRow
from .list_export_data import ListExportData


async def get_list_export_data(
    database: AsyncSession,
    list_id: int,
    current_user: User,
    options: ListExportQuery,
) -> ListExportData:
    task_list = await get_visible_list(
        database,
        list_id,
        current_user,
    )

    assignee = aliased(User, name="export_assignee")
    creator = aliased(User, name="export_creator")
    parent = aliased(Tasks, name="export_parent")

    conditions = [
        Tasks.list_id == task_list.id,
        task_visibility_filter(current_user),
    ]

    if not options.include_subtasks:
        conditions.append(Tasks.parent_task_id.is_(None))

    statement = (
        select(
            Tasks.id.label("id"),
            Tasks.parent_task_id.label("parent_task_id"),
            Tasks.Name.label("title"),
            Tasks.Description.label("description"),
            Tasks.Status.label("status"),
            Tasks.priority.label("priority"),
            Tasks.user_id.label("assignee_id"),
            assignee.username.label("assignee"),
            Tasks.creator_id.label("creator_id"),
            creator.username.label("creator"),
            Tasks.due_at.label("due_at"),
            Tasks.created_at.label("created_at"),
            Tasks.updated_at.label("updated_at"),
        )
        .select_from(Tasks)
        .outerjoin(
            assignee,
            assignee.id == Tasks.user_id,
        )
        .outerjoin(
            creator,
            creator.id == Tasks.creator_id,
        )
        .outerjoin(
            parent,
            parent.id == Tasks.parent_task_id,
        )
        .where(*conditions)
        .order_by(
            func.coalesce(parent.position, Tasks.position),
            func.coalesce(parent.id, Tasks.id),
            case(
                (Tasks.parent_task_id.is_(None), 0),
                else_=1,
            ),
            Tasks.position,
            Tasks.id,
        )
    )

    result = await database.execute(statement)
    task_rows = result.mappings().all()

    labels_by_task: dict[int, list[str]] = {}

    if task_rows:
        selected_task_ids = select(Tasks.id).where(*conditions)

        label_result = await database.execute(
            select(
                TaskLabel.task_id,
                Label.name,
            )
            .select_from(TaskLabel)
            .join(Label, Label.id == TaskLabel.label_id)
            .where(
                TaskLabel.task_id.in_(selected_task_ids),
            )
            .order_by(
                TaskLabel.task_id,
                Label.name,
                Label.id,
            )
        )

        for task_id, label_name in label_result:
            labels_by_task.setdefault(task_id, []).append(
                label_name
            )

    tasks = tuple(
        ExportTaskRow(
            **dict(row),
            labels=tuple(labels_by_task.get(row["id"], [])),
        )
        for row in task_rows
    )

    return ListExportData(
        list_id=task_list.id,
        list_name=task_list.name,
        archived=task_list.archived_at is not None,
        timezone=current_user.timezone,
        exported_at=int(datetime.now(timezone.utc).timestamp()),
        tasks=tasks,
    )