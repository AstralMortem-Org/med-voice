from clinic.application.ports import IClinicUnitOfWork
from clinic.infrastructure.repository import (
    SADepartmentRepository,
    SADoctorRepository,
    SAPatientRepository,
    SAPermissionRepository,
    SARecordRepository,
    SARoleRepository,
    SATranscriptionRepository,
)
from shared.infrastructure.db import SAUnitOfWork


class SAClinicUnitOfWork(SAUnitOfWork, IClinicUnitOfWork):
    @property
    def departments(self) -> SADepartmentRepository:
        return SADepartmentRepository(self.session)

    @property
    def roles(self) -> SARoleRepository:
        return SARoleRepository(self.session)

    @property
    def permissions(self) -> SAPermissionRepository:
        return SAPermissionRepository(self.session)

    @property
    def doctors(self) -> SADoctorRepository:
        return SADoctorRepository(self.session)

    @property
    def patients(self) -> SAPatientRepository:
        return SAPatientRepository(self.session)

    @property
    def records(self) -> SARecordRepository:
        return SARecordRepository(self.session)

    @property
    def transcriptions(self) -> SATranscriptionRepository:
        return SATranscriptionRepository(self.session)
