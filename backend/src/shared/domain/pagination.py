from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class PageParams:
    page: int = 1
    size: int = 50


@dataclass(slots=True, frozen=True)
class Page[T]:
    items: list[T]
    total: int
    page: int
    size: int

    @property
    def pages(self) -> int:
        return -(-self.total // self.size)
