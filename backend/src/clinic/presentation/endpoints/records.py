import mimetypes
import uuid
from collections.abc import AsyncIterator
from datetime import datetime

from fastapi import APIRouter, UploadFile, status
from fastapi.responses import StreamingResponse

from clinic.application.handlers import files as f
from clinic.application.handlers import patients as p
from clinic.application.handlers import records as h
from clinic.domain.repository import RecordFilter
from clinic.presentation.providers import PageDep, StorageDep, UOWDep
from clinic.presentation.schemas import (
    FileResponse,
    MedRecordCreate,
    MedRecordDetailRead,
    MedRecordRead,
    MedRecordUpdate,
    PatientCreate,
    PatientDetailRead,
    PatientRead,
    PatientUpdate,
    TranscriptionCreate,
    TranscriptionDetailRead,
    TranscriptionRead,
)
from clinic.presentation.security import allow
from shared.presentation.schemas import PageResponse

patients = APIRouter(prefix="/patients", tags=["Patients"])
records = APIRouter(prefix="/med-records", tags=["Medical records"])
files = APIRouter(prefix="/files", tags=["Files"])
media = APIRouter(prefix="/media")
routers = [patients, records, files]


@patients.get("/", response_model=PageResponse[PatientRead], dependencies=[allow("patients:retrieve")])
async def list_patients(uow: UOWDep, page: PageDep, search: str = ""):
    return await p.ListPatientsQueryHandler(uow).handle(p.ListPatientsQuery(search, page))


@patients.get("/{patient_id}", response_model=PatientDetailRead, dependencies=[allow("patients:retrieve")])
async def get_patient(patient_id: uuid.UUID, uow: UOWDep):
    return await p.GetPatientQueryHandler(uow).handle(p.GetPatientQuery(patient_id))


@patients.post("/", response_model=PatientDetailRead, dependencies=[allow("patients:create")])
async def create_patient(body: PatientCreate, uow: UOWDep):
    return await p.CreatePatientCommandHandler(uow).handle(p.CreatePatientCommand(body.model_dump()))


@patients.patch("/{patient_id}", response_model=PatientDetailRead, dependencies=[allow("patients:update")])
async def update_patient(patient_id: uuid.UUID, body: PatientUpdate, uow: UOWDep):
    return await p.UpdatePatientCommandHandler(uow).handle(p.UpdatePatientCommand(patient_id, body.changes()))


@patients.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[allow("patients:delete")])
async def delete_patient(patient_id: uuid.UUID, uow: UOWDep) -> None:
    await p.DeletePatientCommandHandler(uow).handle(p.DeletePatientCommand(patient_id))


@records.get("/", response_model=PageResponse[MedRecordRead], dependencies=[allow("medical_records:retrieve")])
async def list_records(
    uow: UOWDep,
    page: PageDep,
    patient_id: uuid.UUID | None = None,
    doctor_id: uuid.UUID | None = None,
    department_id: int | None = None,
    examination_date__gte: datetime | None = None,
    examination_date__lt: datetime | None = None,
):
    filter = RecordFilter(patient_id, doctor_id, department_id, examination_date__gte, examination_date__lt)
    return await h.ListRecordsQueryHandler(uow).handle(h.ListRecordsQuery(filter, page))


@records.get("/{record_id}", response_model=MedRecordDetailRead, dependencies=[allow("medical_records:retrieve")])
async def get_record(record_id: uuid.UUID, uow: UOWDep):
    return await h.GetRecordQueryHandler(uow).handle(h.GetRecordQuery(record_id))


@records.post("/", response_model=MedRecordRead, dependencies=[allow("medical_records:create")])
async def create_record(body: MedRecordCreate, uow: UOWDep):
    return await h.CreateRecordCommandHandler(uow).handle(h.CreateRecordCommand(body.model_dump()))


@records.patch("/{record_id}", response_model=MedRecordRead, dependencies=[allow("medical_records:update")])
async def update_record(record_id: uuid.UUID, body: MedRecordUpdate, uow: UOWDep):
    return await h.UpdateRecordCommandHandler(uow).handle(h.UpdateRecordCommand(record_id, body.changes()))


@records.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[allow("medical_records:delete")])
async def delete_record(record_id: uuid.UUID, uow: UOWDep) -> None:
    await h.DeleteRecordCommandHandler(uow).handle(h.DeleteRecordCommand(record_id))


@records.get(
    "/{record_id}/transcriptions",
    response_model=PageResponse[TranscriptionRead],
    dependencies=[allow("transcriptions:retrieve")],
)
async def list_transcriptions(record_id: uuid.UUID, uow: UOWDep, page: PageDep):
    return await h.ListTranscriptionsQueryHandler(uow).handle(h.ListTranscriptionsQuery(record_id, page))


@records.get(
    "/{record_id}/transcriptions/{transcription_id}",
    response_model=TranscriptionDetailRead,
    dependencies=[allow("transcriptions:retrieve")],
)
async def get_transcription(record_id: uuid.UUID, transcription_id: int, uow: UOWDep):
    return await h.GetTranscriptionQueryHandler(uow).handle(h.GetTranscriptionQuery(record_id, transcription_id))


@records.post(
    "/{record_id}/transcriptions", response_model=TranscriptionRead, dependencies=[allow("transcriptions:create")]
)
async def create_transcription(record_id: uuid.UUID, body: TranscriptionCreate, uow: UOWDep):
    command = h.CreateTranscriptionCommand(record_id, body.model_dump())
    return await h.CreateTranscriptionCommandHandler(uow).handle(command)


@records.delete(
    "/{record_id}/transcriptions/{transcription_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[allow("transcriptions:delete")],
)
async def delete_transcription(record_id: uuid.UUID, transcription_id: int, uow: UOWDep) -> None:
    command = h.DeleteTranscriptionCommand(record_id, transcription_id)
    await h.DeleteTranscriptionCommandHandler(uow).handle(command)


@files.post("/upload", response_model=FileResponse, dependencies=[allow("files:upload")])
async def upload_file(file_path: str, file_name: str, file: UploadFile, storage: StorageDep):
    async def chunks() -> AsyncIterator[bytes]:
        while chunk := await file.read(1024 * 1024):
            yield chunk

    return await f.UploadFileCommandHandler(storage).handle(f.UploadFileCommand(file_path, file_name, chunks()))


# Recordings are medical data, so they need the same permission as transcriptions.
@media.get("/{path:path}", dependencies=[allow("transcriptions:retrieve")], include_in_schema=False)
async def get_media(path: str, storage: StorageDep) -> StreamingResponse:
    content = await f.GetMediaQueryHandler(storage).handle(f.GetMediaQuery(path))
    return StreamingResponse(content, media_type=mimetypes.guess_type(path)[0] or "application/octet-stream")
