from typing import Any

from sqlalchemy import case, func, select
from sqlalchemy.orm import aliased
from sqlalchemy.sql.elements import ColumnElement

from todo_api.enums.task_priority import TaskPriority
from todo_api.models.task import Tasks
from todo_api.schemas.tasks.task_search_query import TaskSearchQuery


def build_task_sort(
    filters: TaskSearchQuery,
) -> tuple[ColumnElement[Any], ...]:
    descending = filters.sort_order == "desc"

    id_order = (
        Tasks.id.desc()
        if descending
        else Tasks.id.asc()
    )

    if filters.sort_by == "position":
        parent = aliased(Tasks)

        parent_position = (
            select(parent.position).where(parent.id == Tasks.parent_task_id)
            .correlate(Tasks).scalar_subquery()
        )

        group_position = case(
            (
                Tasks.parent_task_id.is_(None),
                Tasks.position,
            ),
            else_=parent_position,
        )

        group_id = func.coalesce(
            Tasks.parent_task_id,
            Tasks.id,
        )

        subtask_order = case(
            (Tasks.parent_task_id.is_(None), 0),
            else_=1,
        )

        group_order = (
            group_position.desc()
            if descending
            else group_position.asc()
        )

        group_id_order = (
            group_id.desc()
            if descending
            else group_id.asc()
        )

        position_order = (
            Tasks.position.desc()
            if descending
            else Tasks.position.asc()
        )

        return (
            group_order,
            group_id_order,
            subtask_order.asc(),
            position_order,
            id_order,
        )

    priority_rank = case(
        {
            TaskPriority.LOW.value: 0,
            TaskPriority.MEDIUM.value: 1,
            TaskPriority.HIGH.value: 2,
            TaskPriority.URGENT.value: 3,
        },
        value=Tasks.priority,
        else_=-1,
    )

    sort_fields = {
        "created_at": Tasks.created_at,
        "updated_at": Tasks.updated_at,
        "due_at": Tasks.due_at,
        "priority": priority_rank,
        "title": func.lower(Tasks.Name),
    }

    expression = sort_fields[filters.sort_by]

    primary_order = (
        expression.desc()
        if descending
        else expression.asc()
    )

    return (
        primary_order.nulls_last(),
        id_order,
    )