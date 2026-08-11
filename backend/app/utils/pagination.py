"""Pagination helpers shared by repositories and API layers."""

from __future__ import annotations

from typing import Generic, List, Sequence, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PageParams(BaseModel):
    """Query parameters for offset pagination."""

    page: int = Field(default=1, ge=1, description="Numéro de page (1-based)")
    page_size: int = Field(default=20, ge=1, le=200, description="Taille de page")

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


class PageResult(BaseModel, Generic[T]):
    """Generic paginated envelope."""

    items: List[T]
    total: int
    page: int
    page_size: int
    pages: int

    @classmethod
    def of(
        cls,
        items: Sequence[T],
        *,
        total: int,
        page: int,
        page_size: int,
    ) -> "PageResult[T]":
        pages = (total + page_size - 1) // page_size if page_size > 0 else 0
        return cls(
            items=list(items),
            total=total,
            page=page,
            page_size=page_size,
            pages=pages,
        )
