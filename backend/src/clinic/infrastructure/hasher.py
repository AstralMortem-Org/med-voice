import asyncio
from functools import cached_property

from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from pwdlib.hashers.bcrypt import BcryptHasher

from clinic.application.ports import IHasher


class PwdlibHasher(IHasher):
    """Hashing is slow on purpose, so it runs in a thread and never blocks other requests."""

    def __init__(self) -> None:
        self._hash = PasswordHash((Argon2Hasher(), BcryptHasher()))

    @cached_property
    def _dummy(self) -> str:
        return self._hash.hash("dummy-password-for-timing")

    async def hash(self, password: str) -> str:
        return await asyncio.to_thread(self._hash.hash, password)

    async def verify(self, password: str, hashed: str | None) -> tuple[bool, str | None]:
        if hashed is None:
            await asyncio.to_thread(lambda: self._hash.verify(password, self._dummy))
            return False, None
        return await asyncio.to_thread(self._hash.verify_and_update, password, hashed)
