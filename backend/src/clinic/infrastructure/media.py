import asyncio
import io
import os
import wave
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import BinaryIO

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from pydantic import SecretStr

from clinic.application.exceptions import InvalidFilePath
from clinic.application.ports import IMediaStorage, StoredFile

SALT = 16
CHUNK = 1024 * 1024
TAG = 16


def get_wav_duration(start: bytes) -> int:
    """`start` is the beginning of the file: the header has the length."""
    try:
        with wave.open(io.BytesIO(start), "rb") as file:
            return int(file.getnframes() / file.getframerate())
    except Exception:
        return 0


class EncryptedMediaStorage(IMediaStorage):
    """
    Files are a random salt and AES-256-GCM parts. Every file has its own key, made from the server's key,
    the clinic's folder and the salt. A part's number and "is last" flag are its nonce, so parts cannot be
    reordered or cut off unnoticed.
    """

    def __init__(self, root: Path, key: SecretStr):
        self._root = root.resolve()
        self._key = key.get_secret_value().encode()

    def _inside(self, *parts: str) -> Path | None:
        try:
            path = self._root.joinpath(*parts).resolve()
        except ValueError:  # a null byte
            return None
        return path if self._root in path.parents else None

    def _cipher(self, salt: bytes) -> AESGCM:
        return AESGCM(HKDF(SHA256(), 32, salt, self._root.name.encode()).derive(self._key))

    @staticmethod
    def _nonce(number: int, is_last: bool) -> bytes:
        return number.to_bytes(11) + bytes([is_last])

    async def save(self, folder: str, name: str, chunks: AsyncIterator[bytes]) -> StoredFile:
        path = self._inside(folder, name)
        if path is None:
            raise InvalidFilePath(msg="Недопустимий шлях до файлу")
        path.parent.mkdir(parents=True, exist_ok=True)
        salt = os.urandom(SALT)
        cipher = self._cipher(salt)
        size = number = duration = 0
        rest = b""

        def write(file: BinaryIO, part: bytes, is_last: bool) -> None:
            file.write(cipher.encrypt(self._nonce(number, is_last), part, None))

        with path.open("wb") as file:
            file.write(salt)
            async for chunk in chunks:
                if not size:
                    duration = get_wav_duration(chunk)
                size += len(chunk)
                rest += chunk
                while len(rest) > CHUNK:
                    await asyncio.to_thread(write, file, rest[:CHUNK], False)
                    rest = rest[CHUNK:]
                    number += 1
            await asyncio.to_thread(write, file, rest, True)
        return StoredFile(
            file_path="/media/" + path.relative_to(self._root).as_posix(),
            file_name=name,
            size=size,
            duration=duration if name.endswith(".wav") else None,
        )

    def open(self, path: str) -> Iterator[bytes] | None:
        found = self._inside(path)
        return self._decrypt(found) if found and found.is_file() else None

    def _decrypt(self, path: Path) -> Iterator[bytes]:
        with path.open("rb") as file:
            cipher = self._cipher(file.read(SALT))
            number = 0
            part = file.read(CHUNK + TAG)
            while part:
                following = file.read(CHUNK + TAG)
                yield cipher.decrypt(self._nonce(number, not following), part, None)
                part = following
                number += 1
