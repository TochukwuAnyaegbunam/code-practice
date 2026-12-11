from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.team_members import TeamMembers
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.schemas.teams.team_create import TeamCreate
from todo_api.services.soft_delete.team_is_live import team_is_live

#This is the team creation service
async def create_team(
    database: AsyncSession,
    current_user: User,
    team_data: TeamCreate,
) -> Team:
    creator_id = current_user.id

    team = Team(
        name=team_data.name,
        creator_id=creator_id,
    )

    try:
        database.add(team)
        await database.flush()

        membership = TeamMembers(
            team_id=team.id,
            user_id=creator_id,
        )

        database.add(membership)
        await database.commit()

    except SQLAlchemyError:
        await database.rollback()
        raise

    return team

#This is the team listing service
async def list_teams(
    database: AsyncSession,
    current_user: User,
) -> list[Team]:
    statement = select(Team).where(team_is_live())

    if not current_user.is_admin:
        statement = statement.join(
            TeamMembers,
            TeamMembers.team_id == Team.id,
        ).where(
            TeamMembers.user_id == current_user.id,
        )

    statement = statement.order_by(Team.id)

    result = await database.scalars(statement)

    return list(result.all())
