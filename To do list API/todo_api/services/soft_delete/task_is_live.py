from sqlalchemy import and_, or_, select
from sqlalchemy.orm import aliased
from sqlalchemy.sql.elements import ColumnElement

from todo_api.models.task import Tasks
from todo_api.models.task_list import TaskList
from todo_api.models.teams import Team

from .list_is_live import list_is_live
from .team_is_live import team_is_live


def task_is_live() -> ColumnElement[bool]:
    live_list = (
        select(TaskList.id)
        .where(
            TaskList.id == Tasks.list_id,
            list_is_live(),
        )
        .correlate(Tasks)
        .exists()
    )

    live_team = (
        select(Team.id)
        .where(
            Team.id == Tasks.team_id,
            team_is_live(),
        )
        .correlate(Tasks)
        .exists()
    )

    parent = aliased(Tasks, name="live_parent")

    live_parent = (
        select(parent.id)
        .where(
            parent.id == Tasks.parent_task_id,
            parent.deleted_at.is_(None),
        )
        .correlate(Tasks)
        .exists()
    )

    return and_(
        Tasks.deleted_at.is_(None),
        or_(
            Tasks.list_id.is_(None),
            live_list,
        ),
        or_(
            Tasks.team_id.is_(None),
            live_team,
        ),
        or_(
            Tasks.parent_task_id.is_(None),
            live_parent,
        ),
    )