from sqlalchemy import and_, or_, select, true
from sqlalchemy.sql.elements import ColumnElement

from todo_api.enums.list_role import ListRole
from todo_api.enums.trash_resource_type import TrashResourceType
from todo_api.models.task import Tasks
from todo_api.models.task_attachment import TaskAttachment
from todo_api.models.task_comment import TaskComment
from todo_api.models.task_list import TaskList
from todo_api.models.task_list_member import TaskListMember
from todo_api.models.team_members import TeamMembers
from todo_api.models.teams import Team
from todo_api.models.user import User


def trash_actor_filter(current_user: User) -> ColumnElement[bool]:
    actor = select(User.id).where(
        User.id == current_user.id,
        User.is_active.is_(True),
        User.email_verified.is_(True),
        User.token_version == current_user.token_version,
    )
    if current_user.is_admin:
        actor = actor.where(User.is_admin.is_(True))
    return actor.correlate(None).exists()


def list_scope_visibility(current_user: User) -> ColumnElement[bool]:
    if current_user.is_admin:
        return true()
    member_teams = select(TeamMembers.team_id).where(
        TeamMembers.user_id == current_user.id,
    )
    granted_lists = select(TaskListMember.list_id).where(
        TaskListMember.user_id == current_user.id,
    )
    return or_(
        and_(
            TaskList.team_id.is_(None),
            or_(TaskList.owner_id == current_user.id, TaskList.id.in_(granted_lists)),
        ),
        TaskList.team_id.in_(member_teams),
    )


def list_scope_management(current_user: User) -> ColumnElement[bool]:
    if current_user.is_admin:
        return true()
    return and_(list_scope_visibility(current_user), TaskList.owner_id == current_user.id)


def list_scope_editing(current_user: User) -> ColumnElement[bool]:
    if current_user.is_admin:
        return true()
    editors = select(TaskListMember.list_id).where(
        TaskListMember.user_id == current_user.id,
        TaskListMember.role == ListRole.EDITOR.value,
    )
    return and_(
        list_scope_visibility(current_user),
        or_(TaskList.owner_id == current_user.id, TaskList.id.in_(editors)),
    )


def team_scope_management(current_user: User) -> ColumnElement[bool]:
    if current_user.is_admin:
        return true()
    membership = (
        select(TeamMembers.user_id)
        .where(TeamMembers.team_id == Team.id, TeamMembers.user_id == current_user.id)
        .correlate(Team)
        .exists()
    )
    return and_(Team.creator_id == current_user.id, membership)


def task_scope_visibility(current_user: User) -> ColumnElement[bool]:
    if current_user.is_admin:
        return true()
    member_teams = select(TeamMembers.team_id).where(
        TeamMembers.user_id == current_user.id,
    )
    visible_list = (
        select(TaskList.id)
        .where(TaskList.id == Tasks.list_id, list_scope_visibility(current_user))
        .correlate(Tasks)
        .exists()
    )
    return or_(
        and_(
            Tasks.list_id.is_(None),
            or_(
                and_(Tasks.team_id.is_(None), Tasks.owner_id == current_user.id),
                Tasks.team_id.in_(member_teams),
            ),
        ),
        and_(Tasks.list_id.is_not(None), visible_list),
    )


def task_scope_management(current_user: User) -> ColumnElement[bool]:
    if current_user.is_admin:
        return true()
    edited_list = (
        select(TaskList.id)
        .where(TaskList.id == Tasks.list_id, list_scope_editing(current_user))
        .correlate(Tasks)
        .exists()
    )
    owned_team = (
        select(Team.id)
        .where(Team.id == Tasks.team_id, Team.creator_id == current_user.id)
        .correlate(Tasks)
        .exists()
    )
    return and_(
        task_scope_visibility(current_user),
        or_(
            and_(
                Tasks.list_id.is_(None),
                or_(Tasks.owner_id == current_user.id, owned_team),
            ),
            and_(Tasks.list_id.is_not(None), edited_list),
        ),
    )


def trash_permission_filter(
    resource_type: TrashResourceType,
    current_user: User,
) -> ColumnElement[bool]:
    if current_user.is_admin:
        return true()
    if resource_type == TrashResourceType.TEAM:
        return team_scope_management(current_user)
    if resource_type == TrashResourceType.LIST:
        return list_scope_management(current_user)
    if resource_type == TrashResourceType.TASK:
        return task_scope_management(current_user)

    owned_list = (
        select(TaskList.id)
        .where(TaskList.id == Tasks.list_id, list_scope_management(current_user))
        .correlate(Tasks)
        .exists()
    )

    if resource_type == TrashResourceType.COMMENT:
        return (
            select(Tasks.id)
            .where(
                Tasks.id == TaskComment.task_id,
                task_scope_management(current_user),
                or_(
                    TaskComment.author_id == current_user.id,
                    Tasks.list_id.is_(None),
                    owned_list,
                ),
            )
            .correlate(TaskComment)
            .exists()
        )

    return (
        select(Tasks.id)
        .where(
            Tasks.id == TaskAttachment.task_id,
            task_scope_visibility(current_user),
            or_(
                TaskAttachment.uploader_id == current_user.id,
                owned_list,
                and_(Tasks.list_id.is_(None), task_scope_management(current_user)),
            ),
        )
        .correlate(TaskAttachment)
        .exists()
    )
