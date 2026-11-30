from sqlalchemy import Boolean, Integer, String, BigInteger
from sqlalchemy.orm import mapped_column

#import everything from the database file in the project folder
from todo_api.database import Base


class User(Base):
    __tablename__="users"
    __table_args__={
        "sqlite_autoincrement":True
    }
    id=mapped_column(Integer,primary_key=True)
    username=mapped_column(String(255),unique=True,nullable=False)
    password=mapped_column(String(255),nullable=False)
    email=mapped_column(String(254),unique=True,nullable=False)

    email_verified=mapped_column(
        Boolean,
        default=False,
        server_default="0", #This sets existing ussers to unverified when the database column is added
        nullable=False
    )

    token_version=mapped_column(
        Integer,
        default=0,
        server_default="0",
        nullable=False
    )

    is_active=mapped_column(
        Boolean,default=True,server_default="1",nullable=False
    )

    deactivated_at=mapped_column(
        BigInteger,nullable=True
    )

    display_name=mapped_column(
        String(100),
        nullable=True
    )

    avatar_key=mapped_column(
        String(255),
        nullable=True
    )

    timezone=mapped_column(
        String(64),
        default="UTC",
        server_default="UTC",
        nullable=False
    )

    email_notifications=mapped_column(
        Boolean,
        default=False,
        server_default="0",
        nullable=False
    )

    in_app_notifications=mapped_column(
        Boolean,
        default=False,
        server_default="0",
        nullable=False
    )

    task_reminders=mapped_column(
        Boolean,
        default=False,
        server_default="0",
        nullable=False
    )

    is_admin = mapped_column(
        Boolean,
        default=False,
        server_default="0",
        nullable=False,
)