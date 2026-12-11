from sqlalchemy import and_, or_, select
from sqlalchemy.sql.elements import ColumnElement

from todo_api.models.task_list import TaskList
from todo_api.models.teams import Team

from .team_is_live import team_is_live


def list_is_live() -> ColumnElement[bool]:
    live_team = (
        select(Team.id).where(
            Team.id == TaskList.team_id,
            team_is_live(),
        ).correlate(TaskList).exists()
    )

    return and_(
        TaskList.deleted_at.is_(None),
        or_(
            TaskList.team_id.is_(None),
            live_team,
        ),
    )