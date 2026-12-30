import uuid
from datetime import UTC, datetime, timedelta

import jwt

from clinic.application.exceptions import InvalidToken
from clinic.application.ports import ITokens
from shared.infrastructure.config import Config


class JWTTokens(ITokens):
    def __init__(self, config: Config, realm: uuid.UUID | str):
        self._config = config
        self._audience = f"med-voice:{realm}"  # PyJWT refuses tokens with another audience

    def create(self, doctor_id: uuid.UUID) -> str:
        now = datetime.now(UTC)
        claims = {
            "sub": str(doctor_id),
            "aud": self._audience,
            "iat": now,
            "exp": now + timedelta(seconds=self._config.JWT_EXPIRATION_TIME),
        }
        return jwt.encode(claims, self._config.JWT_SECRET_KEY, algorithm=self._config.JWT_ALGORITHM)

    def decode(self, token: str) -> uuid.UUID:
        try:
            claims = jwt.decode(
                token,
                self._config.JWT_SECRET_KEY,
                algorithms=[self._config.JWT_ALGORITHM],
                audience=self._audience,
                options={"require": ["exp", "aud", "sub"]},
            )
            return uuid.UUID(claims["sub"])
        except (jwt.PyJWTError, ValueError) as e:
            raise InvalidToken() from e
