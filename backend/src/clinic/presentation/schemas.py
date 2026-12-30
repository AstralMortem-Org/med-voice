import uuid
from datetime import date, datetime

from pydantic import Field

from clinic.domain.enums import Gender
from shared.presentation.schemas import Schema


class LoginResponse(Schema):
    access_token: str
    token_type: str = "bearer"


class PermissionRead(Schema):
    permission_id: int
    resource: str
    action: str


class RoleRead(Schema):
    role_id: int
    name: str
    permissions: list[PermissionRead]


class RoleCreate(Schema):
    name: str = Field(min_length=1, max_length=100)
    permission_ids: list[int] = []


class RoleUpdate(Schema):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    permission_ids: list[int] | None = None


class DepartmentCreate(Schema):
    name: str
    description: str | None = None
    contact_phone: str | None = None


class DepartmentUpdate(Schema):
    name: str | None = None
    description: str | None = None
    contact_phone: str | None = None


class DepartmentRead(DepartmentCreate):
    department_id: int
    created_at: datetime
    updated_at: datetime


class DoctorRead(Schema):
    doctor_id: uuid.UUID
    first_name: str
    last_name: str
    middle_name: str
    email: str
    phone_number: str
    birth_data: date
    is_active: bool
    gender: Gender
    specialization: str
    department: DepartmentRead | None
    created_at: datetime
    updated_at: datetime


class DepartmentDetailRead(DepartmentRead):
    doctors: list[DoctorRead]


class PatientRead(Schema):
    patient_id: uuid.UUID
    first_name: str
    last_name: str
    middle_name: str
    phone_number: str
    email: str | None
    birth_data: date
    is_active: bool
    created_at: datetime
    updated_at: datetime


class PatientDetailRead(PatientRead):
    address: str
    gender: Gender


class PatientCreate(Schema):
    first_name: str
    last_name: str
    middle_name: str
    phone_number: str
    email: str | None = None
    address: str
    birth_data: date
    gender: Gender


class PatientUpdate(Schema):
    first_name: str | None = None
    last_name: str | None = None
    middle_name: str | None = None
    phone_number: str | None = None
    email: str | None = None
    address: str | None = None
    birth_data: date | None = None
    gender: Gender | None = None


class DoctorDetailRead(DoctorRead):
    role: RoleRead
    patients: list[PatientRead]


class DoctorCreate(Schema):
    first_name: str
    last_name: str
    middle_name: str
    email: str
    phone_number: str
    birth_data: date
    gender: Gender
    specialization: str
    department_id: int | None = None
    role_id: int | None = None
    password: str


class DoctorUpdate(Schema):
    first_name: str | None = None
    last_name: str | None = None
    middle_name: str | None = None
    email: str | None = None
    phone_number: str | None = None
    birth_data: date | None = None
    gender: Gender | None = None
    specialization: str | None = None
    department_id: int | None = None
    role_id: int | None = None
    password: str | None = None


class TranscriptionCreate(Schema):
    audio_url: str
    audio_duration: int = 0
    transcription_text: str
    is_processed: bool = False
    asr_model: str = "whisper"
    asr_config: dict = {}
    language: str = "uk"


class TranscriptionRead(Schema):
    record_id: uuid.UUID
    transcription_id: int
    audio_url: str
    audio_duration: int
    transcription_text: str
    is_processed: bool
    created_at: datetime
    updated_at: datetime


class TranscriptionDetailRead(TranscriptionRead):
    asr_model: str
    asr_config: dict
    language: str


class MedRecordCreate(Schema):
    patient_id: uuid.UUID
    doctor_id: uuid.UUID
    department_id: int
    examination_date: datetime


class MedRecordUpdate(Schema):
    patient_id: uuid.UUID | None = None
    department_id: int | None = None
    examination_date: datetime | None = None


class MedRecordRead(MedRecordCreate):
    record_id: uuid.UUID
    patient: PatientRead
    doctor: DoctorRead
    department: DepartmentRead
    created_at: datetime
    updated_at: datetime


class MedRecordDetailRead(MedRecordRead):
    transcriptions: list[TranscriptionRead]


class FileResponse(Schema):
    file_path: str
    file_name: str
    duration: int | None = None
    size: int
