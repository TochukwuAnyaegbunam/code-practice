from sqlalchemy.sql.elements import ColumnElement

from todo_api.models.teams import Team


def team_is_live() -> ColumnElement[bool]:
    return Team.deleted_at.is_(None)