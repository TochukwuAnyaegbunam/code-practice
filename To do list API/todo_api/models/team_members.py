from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import mapped_column

from todo_api.database import Base


class TeamMembers(Base):
    __tablename__ = "team_members"

    team_id = mapped_column(Integer,ForeignKey("teams.id"),primary_key=True)

    user_id = mapped_column(Integer,ForeignKey("users.id"),primary_key=True,index=True)