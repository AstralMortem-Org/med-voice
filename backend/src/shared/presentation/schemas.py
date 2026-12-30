from typing import Annotated

from fastapi import Query
from pydantic import BaseModel, ConfigDict

from shared.domain.pagination import PageParams


class Schema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    def changes(self, **kwargs) -> dict:
        """PATCH: fields that were not sent, or are null, stay as they are."""
        return self.model_dump(exclude_unset=True, exclude_none=True, **kwargs)


class PageResponse[T](Schema):
    items: list[T]
    total: int
    page: int
    size: int
    pages: int


def page_params(page: Annotated[int, Query(ge=1)] = 1, size: Annotated[int, Query(ge=1, le=100)] = 50) -> PageParams:
    return PageParams(page, size)
