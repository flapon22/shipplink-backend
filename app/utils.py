from datetime import datetime, timedelta, timezone
from pathlib import Path
import bcrypt
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from app.config import security_settings as settings
from uuid import uuid4
import jwt

from app.core.exceptions import InvalidToken


_serializer = URLSafeTimedSerializer(settings.JWT_SECRET)

APP_DIR = Path(__file__).resolve().parent
# TEMPLATE_DIR = APP_DIR / "templates"
TEMPLATE_DIR = APP_DIR.joinpath("templates")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(
        password.encode("utf-8"),
        password_hash.encode("utf-8"),
    )


def generate_access_token(data: dict, expiry: timedelta = timedelta(days=1)) -> str:
    return jwt.encode(
        payload={
            **data,
            "jti": str(uuid4()),  # Unique identifier for the token
            "exp": datetime.now(timezone.utc) + expiry,
        },
        algorithm=settings.JWT_ALGORITHM,
        key=settings.JWT_SECRET,  # Replace with your actual secret key in .dev file
    )


def decode_access_token(token: str) -> dict | None:
    try:
        return jwt.decode(
            jwt=token,
            key=settings.JWT_SECRET,  # Replace with your actual secret key in .dev file
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.ExpiredSignatureError:
        raise InvalidToken()

    except jwt.PyJWTError:
        return None


def generate_url_safe_token(data: dict, salt: str | None = None) -> str:
    return _serializer.dumps(data, salt=salt)


def decode_url_safe_token(token: str, salt: str | None = None, expiry: timedelta | None = None) -> dict | None:
    try:
        return _serializer.loads(
            token,
            salt=salt,
            max_age=int(expiry.total_seconds()) if expiry else None,
        )
    except (BadSignature, SignatureExpired):
        return None
