from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class Command:
    pass


@dataclass(slots=True, frozen=True)
class Query:
    pass


class CommandHandler[C: Command, R](ABC):
    @abstractmethod
    async def handle(self, cmd: C) -> R: ...


class QueryHandler[Q: Query, R](ABC):
    @abstractmethod
    async def handle(self, query: Q) -> R: ...
