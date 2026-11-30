from sqlalchemy import Integer, String
from sqlalchemy.orm import mapped_column

from todo_api.database import Base


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    token_hash = mapped_column(String(64), primary_key=True)#This stores a hash of the revoked token instead of the actual token
    expires_at = mapped_column(Integer, nullable=False)#This records the expiry of the token so we can remove obsolete entries later