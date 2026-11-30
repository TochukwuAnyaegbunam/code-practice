from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

async def commit_changes(database:AsyncSession)->None:
    try:
        await database.commit()
    except SQLAlchemyError:
        await database.rollback()
        raise