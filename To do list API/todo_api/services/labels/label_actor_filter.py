from sqlalchemy import select
from sqlalchemy.sql.elements import ColumnElement

from todo_api.models.user import User

def label_actor_filter(
    current_user: User,
) -> ColumnElement[bool]:
    active_actor = select(User.id).where(
        User.id == current_user.id,
        User.is_active.is_(True),
        User.email_verified.is_(True),
        User.token_version == current_user.token_version,
    )

    if current_user.is_admin:
        active_actor = active_actor.where(
            User.is_admin.is_(True),
        )

    return active_actor.exists()