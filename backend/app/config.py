"""Configuración: se lee de variables de entorno o del archivo .env."""
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://senalink:senalink_dev@localhost:5432/senalink"
    # Sin valor por defecto a propósito: si falta, la aplicación no arranca.
    secret_key: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    token_max_horas: int = 8                # vida máxima absoluta del token

    # RF-01
    inactividad_minutos: int = 15
    max_intentos_fallidos: int = 5
    bloqueo_minutos: int = 15
    bcrypt_rounds: int = 12

    # RF-10
    max_recurso_mb: int = 5
    max_expresiones_activas: int = 30
    min_expresiones_activas: int = 20

    # RF-02 / RF-03
    max_fotogramas: int = 30
    dim_vector: int = 225                   # 2 manos x 21 x 3  +  33 puntos de postura x 3

    storage_dir: Path = Path("storage")
    cors_origins: list[str] = ["http://localhost:5173"]

    @property
    def max_recurso_bytes(self) -> int:
        return self.max_recurso_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
