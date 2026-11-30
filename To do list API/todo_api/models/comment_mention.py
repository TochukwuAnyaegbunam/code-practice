from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import mapped_column

from todo_api.database import Base

class CommentMention(Base):
    __tablename__ = "task_comment_mentions"

    comment_id = mapped_column(
        Integer,
        ForeignKey(
            "task_comments.id",
            name="fk_comment_mentions_comment_id_task_comments",
            ondelete="CASCADE",
        ),
        primary_key=True,
    )

    user_id = mapped_column(
        Integer,
        ForeignKey(
            "users.id",
            name="fk_comment_mentions_user_id_users",
            ondelete="CASCADE",
        ),
        primary_key=True,
        index=True,
    )