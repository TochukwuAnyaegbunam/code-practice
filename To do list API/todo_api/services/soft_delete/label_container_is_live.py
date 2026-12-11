from sqlalchemy import or_, select
from sqlalchemy.sql.elements import ColumnElement

from todo_api.models.label import Label
from todo_api.models.teams import Team

from .team_is_live import team_is_live


def label_container_is_live() -> ColumnElement[bool]:
    live_team = (
        select(Team.id)
        .where(Team.id == Label.team_id, team_is_live())
        .correlate(Label)
        .exists()
    )
    return or_(Label.team_id.is_(None), live_team)
