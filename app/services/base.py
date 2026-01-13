from typing import Generic, Type, TypeVar
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import SQLModel

from app.core.exceptions import EntityNotFound

ModelType = TypeVar("ModelType", bound=SQLModel)


class BaseService(Generic[ModelType]):
    def __init__(self, model: Type[ModelType], session: AsyncSession):
        self.model = model
        self.session = session

    async def _get(self, id: UUID) -> ModelType:
        usr = await self.session.get(self.model, id)

        if not usr:
            raise EntityNotFound()
        
        return usr
    
    async def _add(self, entity: ModelType) -> ModelType:
        self.session.add(entity)
        await self.session.commit()
        await self.session.refresh(entity)
        return entity
    
    async def _update(self, entity: ModelType) -> ModelType:
        return await self._add(entity)
    
    async def _delete(self, entity: ModelType) -> None:
        await self.session.delete(entity)
    
