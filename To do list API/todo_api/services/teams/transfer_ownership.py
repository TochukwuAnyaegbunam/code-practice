from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.models.team_members import TeamMembers
from todo_api.models.teams import Team
from todo_api.models.user import User
from todo_api.schemas.teams.team_ownership_transfer import TeamOwnershipTransfer
from todo_api.services.audit import record_audit
from todo_api.services.soft_delete.team_is_live import team_is_live
from todo_api.services.teams.exceptions import (
    TeamOwnerNotEligibleError,
    TeamOwnershipConflictError,
)
from todo_api.services.teams.permissions import (
    eligible_team_member_query,
    get_accessible_team,
)
from todo_api.services.transactions import commit_changes


async def transfer_team_ownership(
    database: AsyncSession,
    team_id: int,
    current_user: User,
    transfer_data: TeamOwnershipTransfer,
) -> Team:
    team = await get_accessible_team(
        database,
        team_id,
        current_user,
        require_owner=True,
    )

    old_owner_id = team.creator_id
    new_owner_id = transfer_data.new_owner_id
    eligible_owner = eligible_team_member_query(team_id, new_owner_id)

    if await database.scalar(eligible_owner) is None:
        raise TeamOwnerNotEligibleError()

    if old_owner_id == new_owner_id:
        return team

    statement = (
        update(Team)
        .where(
            Team.id == team_id,
            Team.creator_id == old_owner_id,
            team_is_live(),
            eligible_owner.exists(),
        )
        .values(creator_id=new_owner_id)
    )

    if not current_user.is_admin:
        actor_is_member = (
            select(TeamMembers.user_id)
            .where(
                TeamMembers.team_id == team_id,
                TeamMembers.user_id == current_user.id,
            )
            .exists()
        )

        statement = statement.where(
            Team.creator_id == current_user.id,
            actor_is_member,
        )

    try:
        result = await database.execute(
            statement,
            execution_options={"synchronize_session": False},
        )

        if result.rowcount != 1:
            raise TeamOwnershipConflictError()

        await database.refresh(team)
        await record_audit(
            database,
            action="team.ownership_transferred",
            target_type="team",
            target_id=team_id,
            actor_id=current_user.id,
            team_id=team_id,
            data={
                "before": {"owner_id": old_owner_id},
                "after": {"owner_id": new_owner_id},
            },
        )
        await commit_changes(database)

    except BaseException:
        await database.rollback()
        raise

    return team
