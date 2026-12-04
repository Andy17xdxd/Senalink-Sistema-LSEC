"""Esquemas Pydantic: validan lo que entra y dan forma a lo que sale (RF-07, RF-10, RF-11...)."""
import re
from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, Strict, computed_field, field_validator

from .config import get_settings
from .models import RolUsuario, TipoRecurso
from .texto import normalizar_texto

_USUARIO_SIMPLE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,49}$")
_USUARIO_CORREO = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")


def validar_usuario(v: str) -> str:
    v = v.strip().lower()
    if len(v) > 150 or not (_USUARIO_CORREO.match(v) or _USUARIO_SIMPLE.match(v)):
        raise ValueError("Use un correo válido o un usuario de 3 a 50 caracteres (letras, números, . _ -)")
    return v


def validar_password(v: str) -> str:
    """RF-11: al menos 8 caracteres con letras y números. bcrypt solo admite 72 bytes."""
    if len(v) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres")
    if len(v.encode("utf-8")) > 72:
        raise ValueError("La contraseña no puede superar los 72 bytes")
    if not re.search(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]", v) or not re.search(r"\d", v):
        raise ValueError("La contraseña debe contener letras y números")
    return v


class Salida(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------- autenticación / usuarios
class LoginIn(BaseModel):
    usuario: str = Field(min_length=1, max_length=150)
    password: str = Field(min_length=1, max_length=200)


class UsuarioOut(Salida):
    id: int
    nombre_completo: str
    usuario: str
    rol: RolUsuario
    activo: bool
    ultimo_acceso: datetime | None
    creado_en: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    inactividad_minutos: int
    usuario: UsuarioOut


class UsuarioCrear(BaseModel):
    nombre_completo: str = Field(min_length=3, max_length=150)
    usuario: str
    rol: RolUsuario
    password: str

    _u = field_validator("usuario")(validar_usuario)
    _p = field_validator("password")(validar_password)

    @field_validator("nombre_completo")
    @classmethod
    def _nombre(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 3:
            raise ValueError("El nombre es demasiado corto")
        return v


class UsuarioEditar(BaseModel):
    nombre_completo: str | None = Field(default=None, min_length=3, max_length=150)
    usuario: str | None = None
    rol: RolUsuario | None = None

    @field_validator("usuario")
    @classmethod
    def _u(cls, v: str | None) -> str | None:
        return None if v is None else validar_usuario(v)


class EstadoUsuarioIn(BaseModel):
    activo: bool


class RestablecerPasswordIn(BaseModel):
    nueva_contrasena: str
    _p = field_validator("nueva_contrasena")(validar_password)


# ---------------------------------------------------------------- recursos y catálogo
class RecursoOut(Salida):
    id: int
    tipo: TipoRecurso
    nombre_original: str
    mime_type: str
    tamano_bytes: int

    @computed_field
    @property
    def url(self) -> str:
        return f"/api/recursos/{self.id}/archivo"


class ExpresionCrear(BaseModel):
    codigo: str
    texto: str = Field(min_length=1, max_length=100)
    categoria: str = Field(min_length=2, max_length=50)

    @field_validator("codigo")
    @classmethod
    def _codigo(cls, v: str) -> str:
        v = v.strip().upper()
        if not re.fullmatch(r"[A-Z0-9_-]{2,50}", v):
            raise ValueError("El código usa 2 a 50 letras, números, guion o guion bajo")
        return v

    @field_validator("texto")
    @classmethod
    def _texto(cls, v: str) -> str:
        v = " ".join(v.split())
        if not normalizar_texto(v):
            raise ValueError("El texto debe contener letras o números")
        return v

    @field_validator("categoria")
    @classmethod
    def _categoria(cls, v: str) -> str:
        return " ".join(v.split()).lower()


class ExpresionEditar(BaseModel):
    texto: str | None = Field(default=None, min_length=1, max_length=100)
    categoria: str | None = Field(default=None, min_length=2, max_length=50)

    @field_validator("texto")
    @classmethod
    def _texto(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = " ".join(v.split())
        if not normalizar_texto(v):
            raise ValueError("El texto debe contener letras o números")
        return v

    @field_validator("categoria")
    @classmethod
    def _categoria(cls, v: str | None) -> str | None:
        return None if v is None else " ".join(v.split()).lower()


class ExpresionOut(Salida):
    id: int
    codigo: str
    texto: str
    categoria: str
    activa: bool
    recurso: RecursoOut
    creado_en: datetime
    actualizado_en: datetime


class EstadoExpresionIn(BaseModel):
    activa: bool


_Numero = Annotated[float, Strict(), Field(allow_inf_nan=False, ge=-1000, le=1000)]


class MuestraCrear(BaseModel):
    """Secuencia de hasta 30 fotogramas; cada fotograma es un vector de números (RF-02, RF-10).

    Igual que en el SRS: se rechazan los mensajes con un número de valores incorrecto
    o con datos que no sean numéricos.
    """
    secuencia: list[list[_Numero]]

    @field_validator("secuencia")
    @classmethod
    def _forma(cls, v: list[list[float]]) -> list[list[float]]:
        s = get_settings()
        if not 1 <= len(v) <= s.max_fotogramas:
            raise ValueError(f"La secuencia debe tener entre 1 y {s.max_fotogramas} fotogramas")
        for i, fotograma in enumerate(v):
            if len(fotograma) != s.dim_vector:
                raise ValueError(f"El fotograma {i} tiene {len(fotograma)} valores; se esperan {s.dim_vector}")
        return v


class MuestraOut(Salida):
    id: int
    expresion_id: int
    num_fotogramas: int
    creado_en: datetime


class LetraOut(BaseModel):
    letra: str
    recurso: RecursoOut | None


class AlfabetoOut(BaseModel):
    completo: bool
    letras_faltantes: list[str]
    letras: list[LetraOut]


class ResumenCatalogoOut(BaseModel):
    activas: int
    inactivas: int
    maximo_activas: int
    minimo_activas: int
    cumple_minimo: bool
    muestras_por_expresion: dict[str, int]
    modelo: "EstadoModeloOut"


class EstadoModeloOut(Salida):
    pendiente_entrenamiento: bool
    version: int
    ultima_modificacion_catalogo: datetime | None
    ultimo_entrenamiento: datetime | None


ResumenCatalogoOut.model_rebuild()


# ---------------------------------------------------------------- comunicación (RF-05, RF-09)
class RespuestaVisualIn(BaseModel):
    texto: str = Field(min_length=1, max_length=200)      # RF-07: de 1 a 200 caracteres

    @field_validator("texto")
    @classmethod
    def _limpiar(cls, v: str) -> str:
        v = "".join(c for c in v if c.isprintable() or c in "\n\t").strip()
        if not normalizar_texto(v):
            raise ValueError("Escriba un mensaje de hasta 200 caracteres")
        return v


class ExpresionResueltaOut(BaseModel):
    id: int
    codigo: str
    texto: str
    categoria: str
    recurso: RecursoOut


class ElementoDeletreo(BaseModel):
    tipo: str                       # "letra" | "espacio"
    letra: str | None = None
    recurso_id: int | None = None
    recurso_url: str | None = None


class RespuestaVisualOut(BaseModel):
    en_catalogo: bool               # ¿al menos una parte del mensaje coincide con el catálogo?
    cobertura_completa: bool        # ¿todo el mensaje coincide?
    expresiones: list[ExpresionResueltaOut]
    texto_no_cubierto: str | None
    deletreo: list[ElementoDeletreo] | None
    letras_sin_recurso: list[str]


# ---------------------------------------------------------------- registros (RNF-07)
class RegistroOut(Salida):
    id: int
    fecha: datetime
    usuario_id: int | None
    usuario_texto: str | None
    nivel: str
    accion: str
    entidad: str | None
    entidad_id: str | None
    detalle: dict[str, Any] | None
    ip: str | None


class RegistrosPagina(BaseModel):
    total: int
    limite: int
    desplazamiento: int
    items: list[RegistroOut]


class ErrorReconocimientoIn(BaseModel):
    tipo: str = Field(pattern="^(baja_confianza|sin_coincidencia|sin_manos|modelo_no_disponible|camara)$")
    intentos_seguidos: int | None = Field(default=None, ge=1, le=100)

