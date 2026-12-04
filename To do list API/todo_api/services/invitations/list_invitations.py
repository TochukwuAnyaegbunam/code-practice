from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from todo_api.enums.invitation_status import InvitationStatus
from todo_api.models.invitation import Invitation
from todo_api.models.user import User
from todo_api.schemas.invitations import (
    InvitationListResponse,
    InvitationResponse,
)
from todo_api.services.lists.permissions import get_managed_list
from todo_api.services.teams.permissions import get_accessible_team
from todo_api.services.transactions import commit_changes

from .exceptions import InvitationScopeError
from .expire_invitations import expire_invitations
from .permissions import (
    invitation_actor_filter,
    invitation_management_filter,
    invitation_recipient_filter,
)


async def list_invitations(
    database: AsyncSession,
    current_user: User,
    *,
    team_id: int | None = None,
    list_id: int | None = None,
    status: InvitationStatus | None = None,
    limit: int = 20,
    offset: int = 0,
) -> InvitationListResponse:
    try:
        if team_id is not None and list_id is not None:
            raise InvitationScopeError()

        if team_id is not None:
            await get_accessible_team(
                database,
                team_id,
                current_user,
                require_owner=True,
            )

            scope = and_(
                Invitation.team_id == team_id,
                invitation_management_filter(current_user),
            )

        elif list_id is not None:
            await get_managed_list(
                database,
                list_id,
                current_user,
            )

            scope = and_(
                Invitation.list_id == list_id,
                invitation_management_filter(current_user),
            )

        else:
            scope = invitation_recipient_filter(current_user)

        scope = and_(
            scope,
            invitation_actor_filter(current_user),
        )

        await expire_invitations(database, scope)

        conditions = [scope]

        if status is not None:
            conditions.append(Invitation.status == status.value)

        total = await database.scalar(
            select(func.count(Invitation.id)).where(*conditions)
        )

        result = await database.scalars(
            select(Invitation)
            .where(*conditions)
            .order_by(
                Invitation.created_at.desc(),
                Invitation.id.desc(),
            )
            .limit(limit)
            .offset(offset)
            .execution_options(populate_existing=True)
        )

        response = InvitationListResponse(
            items=[
                InvitationResponse.model_validate(invitation)
                for invitation in result.all()
            ],
            total=total or 0,
            limit=limit,
            offset=offset,
        )

        await commit_changes(database)
        return response

    except BaseException:
        await database.rollback()
        raise