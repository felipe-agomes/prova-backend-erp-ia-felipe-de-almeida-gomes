import datetime

import jwt
from pwdlib import PasswordHash

from app.core.config import get_settings

settings = get_settings()

password_hash = PasswordHash.recommended()


def create_access_token(subject: str) -> str:
    return jwt.encode(
        {
            "exp": datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(minutes=settings.jwt_expire_minutes),
            "sub": subject,
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )


def decode_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError:
        return None

    return payload.get("sub")
