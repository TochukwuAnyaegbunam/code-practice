from sqlalchemy import ForeignKey,Integer,String
from sqlalchemy.orm import mapped_column

from todo_api.database import Base


class Team(Base):
    __tablename__="teams"
    id=mapped_column(Integer,primary_key=True)
    name=mapped_column(String(100),nullable=False)
    creator_id=mapped_column(Integer,ForeignKey("users.id"),nullable=False,index=True)