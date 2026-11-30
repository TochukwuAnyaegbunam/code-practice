from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Select

from todo_api.models.team_members import TeamMembers
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.services.teams.exceptions import TeamNotFoundError, TeamPermissionError


async def get_accessible_team(
    database: AsyncSession,
    team_id: int,
    current_user: User,
    require_owner: bool = False,
) -> Team:
    team = await database.get(Team, team_id)

    if team is None:
        raise TeamNotFoundError()

    if current_user.is_admin:
        return team

    membership = await database.get(TeamMembers, (team_id, current_user.id))

    if membership is None:
        raise TeamNotFoundError()

    if require_owner and team.creator_id != current_user.id:
        raise TeamPermissionError()

    return team


def eligible_team_member_query(team_id: int, user_id: int) -> Select:
    return (
        select(User.id)
        .join(TeamMembers, TeamMembers.user_id == User.id)
        .where(
            User.id == user_id,
            User.is_active.is_(True),
            User.email_verified.is_(True),
            TeamMembers.team_id == team_id,
        )
    )
