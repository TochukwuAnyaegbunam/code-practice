from sqlalchemy import or_, select
from sqlalchemy.sql import Select

from todo_api.models.task_list import TaskList
from todo_api.models.task_list_member import TaskListMember
from todo_api.models.team_members import TeamMembers
from todo_api.models.user import User
from todo_api.models.teams import Team
from todo_api.services.soft_delete.list_is_live import list_is_live
from todo_api.services.soft_delete.team_is_live import team_is_live

def eligible_assignee_query(
    assignee_id: int,
    *,
    team_id: int | None,
    list_id: int | None,
    personal_owner_id: int,
) -> Select:
    query = select(User.id).where(
        User.id == assignee_id,
        User.is_active.is_(True),
        User.email_verified.is_(True),
    )

    if team_id is not None:
        team_member = select(TeamMembers.user_id).join(
            Team, Team.id == TeamMembers.team_id,
        ).where(
            TeamMembers.team_id == team_id,
            TeamMembers.user_id == assignee_id,
            team_is_live(),
        ).exists()

        query = query.where(team_member)

        if list_id is not None:
            matching_list = select(TaskList.id).where(
                TaskList.id == list_id,
                TaskList.team_id == team_id,
                list_is_live(),
            ).exists()

            query = query.where(matching_list)

    elif list_id is not None:
        explicit_member = select(TaskListMember.user_id).where(
            TaskListMember.list_id == list_id,
            TaskListMember.user_id == assignee_id,
        ).exists()

        personal_list_access = select(TaskList.id).where(
            TaskList.id == list_id,
            TaskList.team_id.is_(None),
            list_is_live(),
            or_(
                TaskList.owner_id == assignee_id,
                explicit_member,
            ),
        ).exists()

        query = query.where(personal_list_access)

    else:
        query = query.where(User.id == personal_owner_id)

    return query
