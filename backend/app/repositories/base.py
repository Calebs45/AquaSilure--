"""Generic async repository — Repository Pattern base class."""

from __future__ import annotations

from typing import Any, Generic, List, Optional, Sequence, Type, TypeVar

from sqlalchemy import Select, asc, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    """
    CRUD + pagination / filtering / sorting helpers.

    Concrete repositories specialise query methods; services never touch SQL.
    """

    def __init__(self, model: Type[ModelT], session: AsyncSession) -> None:
        self.model = model
        self.session = session

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    async def find_by_id(self, id_value: Any, id_attr: str) -> Optional[ModelT]:
        column = getattr(self.model, id_attr)
        result = await self.session.execute(select(self.model).where(column == id_value))
        return result.scalar_one_or_none()

    # Alias used across the codebase
    async def get_by_id(self, id_value: Any, id_attr: str) -> Optional[ModelT]:
        return await self.find_by_id(id_value, id_attr)

    async def find_all(
        self,
        *filters: Any,
        offset: int = 0,
        limit: int = 100,
        order_by: Any = None,
        order_desc: bool = False,
    ) -> Sequence[ModelT]:
        stmt: Select[Any] = select(self.model)
        if filters:
            stmt = stmt.where(*filters)
        if order_by is not None:
            stmt = stmt.order_by(desc(order_by) if order_desc else asc(order_by))
        stmt = stmt.offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def list(
        self,
        *filters: Any,
        offset: int = 0,
        limit: int = 100,
        order_by: Any = None,
    ) -> Sequence[ModelT]:
        return await self.find_all(
            *filters, offset=offset, limit=limit, order_by=order_by
        )

    async def count(self, *filters: Any) -> int:
        stmt = select(func.count()).select_from(self.model)
        if filters:
            stmt = stmt.where(*filters)
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def paginate(
        self,
        *filters: Any,
        page: int = 1,
        page_size: int = 20,
        order_by: Any = None,
        order_desc: bool = False,
    ) -> tuple[Sequence[ModelT], int]:
        """Return (items, total) for the requested page."""
        total = await self.count(*filters)
        offset = max(page - 1, 0) * page_size
        items = await self.find_all(
            *filters,
            offset=offset,
            limit=page_size,
            order_by=order_by,
            order_desc=order_desc,
        )
        return items, total

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    async def create(self, entity: ModelT) -> ModelT:
        self.session.add(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def add(self, entity: ModelT) -> ModelT:
        """Alias of create() for backward compatibility."""
        return await self.create(entity)

    async def update(self, entity: ModelT, **fields: Any) -> ModelT:
        for key, value in fields.items():
            if value is not None and hasattr(entity, key):
                setattr(entity, key, value)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def delete(self, entity: ModelT) -> None:
        await self.session.delete(entity)
        await self.session.flush()

    async def delete_by_id(self, id_value: Any, id_attr: str) -> bool:
        entity = await self.find_by_id(id_value, id_attr)
        if entity is None:
            return False
        await self.delete(entity)
        return True
