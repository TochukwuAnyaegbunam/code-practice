from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.team_members import TeamMembers
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.models.task_list import TaskList
from todo_api.models.task_list_member import TaskListMember
from todo_api.schemas.teams.team_member_add import TeamMemberAdd
from todo_api.services.teams.permissions import get_accessible_team
from todo_api.services.teams.exceptions import (
    MemberAccountNotFoundError,
    TeamCreatorRemovalError,
    TeamMemberAlreadyExistsError,
    TeamPermissionError,
    TeamListOwnershipError
)

#This function lists the members of a team
async def list_members(
    database: AsyncSession,
    team_id: int,
    current_user: User,
) -> list[User]:
    await get_accessible_team(
        database,
        team_id,
        current_user,
    )

    statement = (
        select(User).join(TeamMembers, TeamMembers.user_id == User.id).where(TeamMembers.team_id == team_id).order_by(User.id)
    )

    result = await database.scalars(statement)

    return list(result.all())

#This  function adds members to a team
async def add_member(
    database: AsyncSession,
    team_id: int,
    current_user: User,
    member_data: TeamMemberAdd,
) -> User:
    await get_accessible_team(
        database,
        team_id,
        current_user,
        require_owner=True,
    )

    member = await database.scalar(
        select(User).where(User.email == str(member_data.email),User.email_verified.is_(True))
    )

    if member is None:
        raise MemberAccountNotFoundError()

    member_id = member.id

    existing_membership = await database.get(
        TeamMembers,
        (team_id, member_id),
    )

    if existing_membership is not None:
        raise TeamMemberAlreadyExistsError()

    database.add(
        TeamMembers(
            team_id=team_id,
            user_id=member_id,
        )
    )

    try:
        await database.commit()
    except IntegrityError as error:
        await database.rollback()

        existing_membership = await database.get(
            TeamMembers,
            (team_id, member_id),
        )

        if existing_membership is not None:
            raise TeamMemberAlreadyExistsError() from error

        raise
    except SQLAlchemyError:
        await database.rollback()
        raise

    return member

#This removes a member/uers from a team
async def remove_member(
    database: AsyncSession,
    team_id: int,
    member_id: int,
    current_user: User,
) -> None:
    team = await get_accessible_team(
        database,
        team_id,
        current_user,
        require_owner=True,
    )

    if member_id == team.creator_id:
        raise TeamCreatorRemovalError()

    owned_lists = select(TaskList.id).where(
        TaskList.team_id == team_id,
        TaskList.owner_id == member_id,
    )

    if await database.scalar(owned_lists.limit(1)) is not None:
        raise TeamListOwnershipError()

    allowed_team = select(Team.id).where(
        Team.id == team_id,
        Team.creator_id != member_id,
    )

    if not current_user.is_admin:
        allowed_team = allowed_team.where(Team.creator_id == current_user.id)

    statement = delete(TeamMembers).where(
        TeamMembers.team_id == team_id,
        TeamMembers.user_id == member_id,
        allowed_team.exists(),
        ~owned_lists.exists(),
    )

    try:
        result = await database.execute(
            statement,
            execution_options={"synchronize_session": False},
        )

        if result.rowcount == 0:
            if await database.scalar(owned_lists.limit(1)) is not None:
                raise TeamListOwnershipError()
            await database.refresh(team)

            if member_id == team.creator_id:
                raise TeamCreatorRemovalError()

            if not current_user.is_admin and team.creator_id != current_user.id:
                raise TeamPermissionError()

            if result.rowcount == 1:
                team_list_ids = select(TaskList.id).where(
                TaskList.team_id == team_id,
            )

            await database.execute(
                delete(TaskListMember).where(
                    TaskListMember.user_id == member_id,
                    TaskListMember.list_id.in_(team_list_ids),
                ),
                execution_options={"synchronize_session": False},
            )

        await database.commit()

    except (SQLAlchemyError, TeamCreatorRemovalError, TeamPermissionError, TeamListOwnershipError):
        await database.rollback()
        raise

