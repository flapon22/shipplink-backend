from typing import Annotated
from fastapi import Depends
from fastapi.concurrency import asynccontextmanager
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel

from app.config import db_settings as settings
# from .models import Shipment


engine = create_async_engine(
    url = settings.POSTGRES_URL,
    connect_args={"ssl": "require"},
    echo=True,
)


async_session_maker = sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


async def create_db_tables():
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)


# ✅ Dependency para FastAPI
async def get_session():
    async with async_session_maker() as session:
        yield session


# ✅ Context manager para scripts (seed, CLI, etc.)
@asynccontextmanager
async def session_context():
    async with async_session_maker() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]

# session = Session(bind=engine)
# session.get(
#     Shipment,
#     12701
# )
# session.add(
#     Shipment(id=12701)
# )
# session.commit()
