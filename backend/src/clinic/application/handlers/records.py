import uuid
from dataclasses import dataclass
from typing import Any

from clinic.application.exceptions import ItemNotFound
from clinic.application.ports import IClinicUnitOfWork
from clinic.domain.entities import MedicalRecord, Transcription
from clinic.domain.repository import RecordFilter
from shared.application.messages import Command, CommandHandler, Query, QueryHandler
from shared.domain.pagination import Page, PageParams


async def load_record(uow: IClinicUnitOfWork, record_id: uuid.UUID) -> MedicalRecord:
    record = await uow.records.get(record_id)
    if record is None:
        raise ItemNotFound({"record_id": str(record_id)}, msg="Медичний запис не знайдено")
    return record


async def load_transcription(uow: IClinicUnitOfWork, record_id: uuid.UUID, transcription_id: int) -> Transcription:
    transcription = await uow.transcriptions.get((transcription_id, record_id))
    if transcription is None:
        raise ItemNotFound({"transcription_id": transcription_id}, msg="Транскрипцію не знайдено")
    return transcription


@dataclass(slots=True, frozen=True)
class ListRecordsQuery(Query):
    filter: RecordFilter
    page: PageParams


class ListRecordsQueryHandler(QueryHandler[ListRecordsQuery, Page[MedicalRecord]]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, query: ListRecordsQuery) -> Page[MedicalRecord]:
        async with self._uow:
            return await self._uow.records.find(query.filter, query.page)


@dataclass(slots=True, frozen=True)
class GetRecordQuery(Query):
    record_id: uuid.UUID


class GetRecordQueryHandler(QueryHandler[GetRecordQuery, MedicalRecord]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, query: GetRecordQuery) -> MedicalRecord:
        async with self._uow:
            return await load_record(self._uow, query.record_id)


@dataclass(slots=True, frozen=True)
class CreateRecordCommand(Command):
    record: dict[str, Any]


class CreateRecordCommandHandler(CommandHandler[CreateRecordCommand, MedicalRecord]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: CreateRecordCommand) -> MedicalRecord:
        record = MedicalRecord(**cmd.record)
        async with self._uow:
            await self._uow.records.add(record)
            await self._uow.commit()
            return await load_record(self._uow, record.record_id)


@dataclass(slots=True, frozen=True)
class UpdateRecordCommand(Command):
    record_id: uuid.UUID
    changes: dict[str, Any]


class UpdateRecordCommandHandler(CommandHandler[UpdateRecordCommand, MedicalRecord]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: UpdateRecordCommand) -> MedicalRecord:
        async with self._uow:
            record = await load_record(self._uow, cmd.record_id)
            record.change(cmd.changes)
            await self._uow.commit()
            return await load_record(self._uow, cmd.record_id)


@dataclass(slots=True, frozen=True)
class DeleteRecordCommand(Command):
    record_id: uuid.UUID


class DeleteRecordCommandHandler(CommandHandler[DeleteRecordCommand, None]):
    """A record that still has transcriptions is refused by the database."""

    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteRecordCommand) -> None:
        async with self._uow:
            await self._uow.records.delete(await load_record(self._uow, cmd.record_id))
            await self._uow.commit()


@dataclass(slots=True, frozen=True)
class ListTranscriptionsQuery(Query):
    record_id: uuid.UUID
    page: PageParams


class ListTranscriptionsQueryHandler(QueryHandler[ListTranscriptionsQuery, Page[Transcription]]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, query: ListTranscriptionsQuery) -> Page[Transcription]:
        async with self._uow:
            return await self._uow.transcriptions.list(query.record_id, query.page)


@dataclass(slots=True, frozen=True)
class GetTranscriptionQuery(Query):
    record_id: uuid.UUID
    transcription_id: int


class GetTranscriptionQueryHandler(QueryHandler[GetTranscriptionQuery, Transcription]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, query: GetTranscriptionQuery) -> Transcription:
        async with self._uow:
            return await load_transcription(self._uow, query.record_id, query.transcription_id)


@dataclass(slots=True, frozen=True)
class CreateTranscriptionCommand(Command):
    record_id: uuid.UUID
    transcription: dict[str, Any]


class CreateTranscriptionCommandHandler(CommandHandler[CreateTranscriptionCommand, Transcription]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: CreateTranscriptionCommand) -> Transcription:
        transcription = Transcription(record_id=cmd.record_id, **cmd.transcription)
        async with self._uow:
            await self._uow.transcriptions.add(transcription)
            await self._uow.commit()
            return transcription


@dataclass(slots=True, frozen=True)
class DeleteTranscriptionCommand(Command):
    record_id: uuid.UUID
    transcription_id: int


class DeleteTranscriptionCommandHandler(CommandHandler[DeleteTranscriptionCommand, None]):
    def __init__(self, uow: IClinicUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteTranscriptionCommand) -> None:
        async with self._uow:
            transcription = await load_transcription(self._uow, cmd.record_id, cmd.transcription_id)
            await self._uow.transcriptions.delete(transcription)
            await self._uow.commit()
