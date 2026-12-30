import uuid

import pytest
from cryptography.exceptions import InvalidTag
from pydantic import SecretStr

from clinic.application.exceptions import InvalidToken
from clinic.infrastructure.jwt_tokens import JWTTokens
from clinic.infrastructure.media import CHUNK, EncryptedMediaStorage
from shared.infrastructure.config import Config


def test_media_needs_transcription_access(client):
    assert client.get("/media/a.wav").status_code == 401
    client.login("patients:retrieve")
    assert client.get("/media/a.wav").status_code == 403
    client.login("transcriptions:retrieve")
    assert client.get("/media/no-such-file.wav").status_code == 404


@pytest.mark.parametrize(
    "path,name", [("../..", "evil"), ("..", "tenant_beta/evil"), ("records", "../../evil"), ("/etc", "evil")]
)
def test_upload_cannot_leave_the_clinic_folder(client, tmp_path, path, name):
    client.login("files:upload")
    response = client.post("/api/v1/files/upload", params={"file_path": path, "file_name": name}, files={"file": b"x"})
    assert response.status_code == 400
    assert not list(tmp_path.rglob("evil"))


def test_uploaded_file_can_be_read_back(client, tmp_path):
    client.login("files:upload", "transcriptions:retrieve")
    params = {"file_path": "records/1/", "file_name": "a.wav"}
    response = client.post("/api/v1/files/upload", params=params, files={"file": b"x"})
    assert response.json() == {"file_path": "/media/records/1/a.wav", "file_name": "a.wav", "duration": 0, "size": 1}
    assert client.get("/media/records/1/a.wav").content == b"x"

    (tmp_path / "tenant_beta").mkdir()
    (tmp_path / "tenant_beta" / "secret.wav").write_bytes(b"other clinic")
    assert client.get("/media/%2e%2e/tenant_beta/secret.wav").status_code == 404


def test_token_of_another_clinic_is_invalid():
    config = Config(JWT_SECRET_KEY="k" * 32)
    tenant_id, doctor_id = uuid.uuid4(), uuid.uuid4()
    token = JWTTokens(config, tenant_id).create(doctor_id)
    assert JWTTokens(config, tenant_id).decode(token) == doctor_id
    with pytest.raises(InvalidToken):
        JWTTokens(config, uuid.uuid4()).decode(token)


def test_published_jwt_secret_is_replaced():
    assert len(Config(JWT_SECRET_KEY="REPLACE ME").JWT_SECRET_KEY) > 40
    assert Config(JWT_SECRET_KEY="mine").JWT_SECRET_KEY == "mine"


def test_server_does_not_start_without_encryption_key():
    with pytest.raises(ValueError, match="DATA_ENCRYPTION_KEY"):
        Config(DEBUG=False, DATA_ENCRYPTION_KEY="short")


@pytest.mark.parametrize("size", [0, 1, CHUNK - 1, CHUNK, CHUNK + 1, 3 * CHUNK])
async def test_recordings_are_encrypted(tmp_path, size):
    data = (b"speech" * (size // 6 + 1))[:size]

    async def chunks():
        for start in range(0, size, 700_000):
            yield data[start : start + 700_000]

    storage = EncryptedMediaStorage(tmp_path / "tenant_a", SecretStr("k" * 32))
    assert (await storage.save("r", "a.bin", chunks())).size == size
    assert b"".join(storage.open("r/a.bin")) == data
    file = tmp_path / "tenant_a" / "r" / "a.bin"
    stored = file.read_bytes()
    assert b"speechspeech" not in stored

    broken = [stored[:-1], stored[:-1] + bytes([stored[-1] ^ 1])]
    if size > CHUNK:
        broken.append(stored[: 16 + CHUNK + 16])  # the end was cut off exactly between two parts
    for content in broken:
        file.write_bytes(content)
        with pytest.raises(InvalidTag):
            b"".join(storage.open("r/a.bin"))

    # Another clinic's key does not fit.
    (tmp_path / "tenant_b").mkdir()
    (tmp_path / "tenant_b" / "a.bin").write_bytes(stored)
    with pytest.raises(InvalidTag):
        b"".join(EncryptedMediaStorage(tmp_path / "tenant_b", SecretStr("k" * 32)).open("a.bin"))
