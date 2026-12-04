"""Contraseñas (bcrypt) y tokens (JWT)."""
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from .config import get_settings


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def hash_password(password: str) -> str:
    """bcrypt genera una sal aleatoria por contraseña y la guarda dentro del hash (RNF-05)."""
    sal = bcrypt.gensalt(rounds=get_settings().bcrypt_rounds)
    return bcrypt.hashpw(password.encode("utf-8"), sal).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], password_hash.encode("ascii"))
    except ValueError:
        return False


# Hash de relleno: se compara cuando el usuario no existe, para que responder tarde lo mismo
# y no revelar qué usuarios existen.
_HASH_RELLENO = hash_password("relleno-" + uuid.uuid4().hex)


def verificar_con_relleno(password: str) -> None:
    verify_password(password, _HASH_RELLENO)


def crear_token(usuario_id: int, sesion_id: uuid.UUID) -> str:
    s = get_settings()
    ahora = utcnow()
    carga = {"sub": str(usuario_id), "jti": str(sesion_id), "iat": ahora,
             "exp": ahora + timedelta(hours=s.token_max_horas)}
    return jwt.encode(carga, s.secret_key, algorithm=s.jwt_algorithm)


def decodificar_token(token: str) -> dict:
    s = get_settings()
    return jwt.decode(token, s.secret_key, algorithms=[s.jwt_algorithm],
                      options={"require": ["exp", "sub", "jti"]})
