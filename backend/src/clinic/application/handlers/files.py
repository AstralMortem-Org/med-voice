from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass

from clinic.application.exceptions import ItemNotFound
from clinic.application.ports import IMediaStorage, StoredFile
from shared.application.messages import Command, CommandHandler, Query, QueryHandler


@dataclass(slots=True, frozen=True)
class UploadFileCommand(Command):
    folder: str
    name: str
    chunks: AsyncIterator[bytes]


class UploadFileCommandHandler(CommandHandler[UploadFileCommand, StoredFile]):
    def __init__(self, storage: IMediaStorage):
        self._storage = storage

    async def handle(self, cmd: UploadFileCommand) -> StoredFile:
        return await self._storage.save(cmd.folder, cmd.name, cmd.chunks)


@dataclass(slots=True, frozen=True)
class GetMediaQuery(Query):
    path: str


class GetMediaQueryHandler(QueryHandler[GetMediaQuery, Iterator[bytes]]):
    def __init__(self, storage: IMediaStorage):
        self._storage = storage

    async def handle(self, query: GetMediaQuery) -> Iterator[bytes]:
        content = self._storage.open(query.path)
        if content is None:
            raise ItemNotFound({"path": query.path}, msg="Файл не знайдено")
        return content
