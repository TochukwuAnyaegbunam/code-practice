from sqlalchemy import or_, select
from sqlalchemy.sql.elements import ColumnElement

from todo_api.models.invitation import Invitation
from todo_api.models.task_list import TaskList
from todo_api.models.teams import Team

from .list_is_live import list_is_live
from .team_is_live import team_is_live


def invitation_destination_is_live() -> ColumnElement[bool]:
    live_team = (
        select(Team.id)
        .where(Team.id == Invitation.team_id, team_is_live())
        .correlate(Invitation)
        .exists()
    )
    live_list = (
        select(TaskList.id)
        .where(TaskList.id == Invitation.list_id, list_is_live())
        .correlate(Invitation)
        .exists()
    )
    return or_(live_team, live_list)
