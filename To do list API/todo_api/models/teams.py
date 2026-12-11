from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import mapped_column

from todo_api.database import Base


class Team(Base):
    __tablename__="teams"
    __table_args__ = (
        CheckConstraint(
            "(deleted_at IS NULL AND purge_after IS NULL AND "
            "deleted_by_id IS NULL AND deletion_batch_id IS NULL) OR "
            "(deleted_at IS NOT NULL AND purge_after IS NOT NULL AND "
            "purge_after > deleted_at AND deletion_batch_id IS NOT NULL)",
            name="ck_teams_soft_delete_state",
        ),
        {"sqlite_autoincrement": True},
    )
    id=mapped_column(Integer,primary_key=True)
    name=mapped_column(String(100),nullable=False)
    creator_id=mapped_column(Integer,ForeignKey("users.id"),nullable=False,index=True)

    deleted_at = mapped_column(BigInteger, nullable=True)
    purge_after = mapped_column(BigInteger, nullable=True, index=True)
    deleted_by_id = mapped_column(Integer, nullable=True)
    deletion_batch_id = mapped_column(String(32), nullable=True, index=True)
