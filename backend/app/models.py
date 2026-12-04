"""Modelos SQLAlchemy = tablas de la base de datos.

Qué guarda cada tabla (ver también README.md):

* usuario              cuentas del personal del hospital y administradores (RF-01, RF-11)
* sesion               sesiones iniciadas; permite cerrar sesión e inactividad de 15 min (RF-01)
* recurso_visual       archivos de video/animación/imagen: metadatos y ruta en disco (RF-09, RF-10)
* expresion            catálogo de expresiones de la LSEC (RF-10)
* muestra_entrenamiento secuencias de puntos (NO imágenes) para entrenar el modelo (RF-10)
* letra_alfabeto       un recurso visual por letra del alfabeto manual (RF-09, RF-10)
* estado_modelo        una sola fila: ¿el modelo está "pendiente de entrenamiento"? (RF-10)
* registro_actividad   bitácora de solo inserción (RNF-07)
"""
import enum
import uuid
from datetime import datetime

from sqlalchemy import (BigInteger, Boolean, CheckConstraint, DateTime, Enum, ForeignKey,
                        Index, Integer, String, Uuid, func, text)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def _enum(clase: type[enum.Enum], nombre: str) -> Enum:
    """Enumeración guardada como texto + restricción CHECK (más simple de migrar que un ENUM nativo)."""
    return Enum(clase, name=nombre, native_enum=False, length=20, create_constraint=True,
                values_callable=lambda e: [m.value for m in e])


class RolUsuario(str, enum.Enum):
    PERSONAL = "personal"
    ADMINISTRADOR = "administrador"


class TipoRecurso(str, enum.Enum):
    VIDEO = "video"
    ANIMACION = "animacion"
    IMAGEN = "imagen"


TS = DateTime(timezone=True)


class Usuario(Base):
    __tablename__ = "usuario"
    __table_args__ = (
        CheckConstraint("usuario = lower(usuario)", name="usuario_en_minusculas"),
        CheckConstraint("intentos_fallidos >= 0", name="intentos_no_negativos"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre_completo: Mapped[str] = mapped_column(String(150))
    usuario: Mapped[str] = mapped_column(String(150), unique=True)          # usuario o correo
    password_hash: Mapped[str] = mapped_column(String(255))                 # bcrypt, nunca la clave
    rol: Mapped[RolUsuario] = mapped_column(_enum(RolUsuario, "rol_valido"))
    activo: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    intentos_fallidos: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    bloqueado_hasta: Mapped[datetime | None] = mapped_column(TS)
    ultimo_acceso: Mapped[datetime | None] = mapped_column(TS)
    creado_en: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    actualizado_en: Mapped[datetime] = mapped_column(TS, server_default=func.now(), onupdate=func.now())


class Sesion(Base):
    __tablename__ = "sesion"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)   # = jti del token
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuario.id", ondelete="CASCADE"), index=True)
    creada_en: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    ultima_actividad: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    cerrada_en: Mapped[datetime | None] = mapped_column(TS)
    ip: Mapped[str | None] = mapped_column(String(45))

    usuario: Mapped[Usuario] = relationship()


class RecursoVisual(Base):
    __tablename__ = "recurso_visual"
    __table_args__ = (CheckConstraint("tamano_bytes > 0", name="tamano_positivo"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tipo: Mapped[TipoRecurso] = mapped_column(_enum(TipoRecurso, "tipo_recurso_valido"))
    nombre_original: Mapped[str] = mapped_column(String(255))
    ruta: Mapped[str] = mapped_column(String(500), unique=True)    # relativa a STORAGE_DIR
    mime_type: Mapped[str] = mapped_column(String(100))
    tamano_bytes: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    creado_en: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    creado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))


class Expresion(Base):
    __tablename__ = "expresion"
    __table_args__ = (CheckConstraint("codigo ~ '^[A-Z0-9_-]{2,50}$'", name="codigo_formato"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(50), unique=True)
    texto: Mapped[str] = mapped_column(String(100))
    # Texto sin mayúsculas, tildes ni signos: sirve para comparar y evita duplicados (RF-09, RF-10)
    texto_normalizado: Mapped[str] = mapped_column(String(100), unique=True)
    categoria: Mapped[str] = mapped_column(String(50), index=True)
    recurso_id: Mapped[int] = mapped_column(ForeignKey("recurso_visual.id", ondelete="RESTRICT"))
    activa: Mapped[bool] = mapped_column(Boolean, server_default=text("true"), index=True)
    creado_en: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    actualizado_en: Mapped[datetime] = mapped_column(TS, server_default=func.now(), onupdate=func.now())
    creado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))

    recurso: Mapped[RecursoVisual] = relationship(lazy="joined")


class MuestraEntrenamiento(Base):
    __tablename__ = "muestra_entrenamiento"
    __table_args__ = (CheckConstraint("num_fotogramas >= 1", name="al_menos_un_fotograma"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    expresion_id: Mapped[int] = mapped_column(ForeignKey("expresion.id", ondelete="RESTRICT"), index=True)
    secuencia: Mapped[list] = mapped_column(JSONB)     # [[v1..vN], [v1..vN], ...]  (solo números)
    num_fotogramas: Mapped[int] = mapped_column(Integer)
    creado_en: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    creado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))


class LetraAlfabeto(Base):
    __tablename__ = "letra_alfabeto"
    __table_args__ = (CheckConstraint("letra ~ '^[A-ZÑ]$'", name="letra_valida"),)

    letra: Mapped[str] = mapped_column(String(1), primary_key=True)
    recurso_id: Mapped[int] = mapped_column(ForeignKey("recurso_visual.id", ondelete="RESTRICT"))
    actualizado_en: Mapped[datetime] = mapped_column(TS, server_default=func.now(), onupdate=func.now())

    recurso: Mapped[RecursoVisual] = relationship(lazy="joined")


class EstadoModelo(Base):
    __tablename__ = "estado_modelo"
    __table_args__ = (CheckConstraint("id = 1", name="fila_unica"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False, default=1)
    pendiente_entrenamiento: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    version: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    ultima_modificacion_catalogo: Mapped[datetime | None] = mapped_column(TS)
    ultimo_entrenamiento: Mapped[datetime | None] = mapped_column(TS)


class RegistroActividad(Base):
    __tablename__ = "registro_actividad"
    __table_args__ = (
        CheckConstraint("nivel IN ('info','advertencia','error')", name="nivel_valido"),
        Index("ix_registro_actividad_fecha", "fecha"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    fecha: Mapped[datetime] = mapped_column(TS, server_default=func.now())
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"), index=True)
    usuario_texto: Mapped[str | None] = mapped_column(String(150))   # usuario escrito en intentos de acceso sin cuenta
    nivel: Mapped[str] = mapped_column(String(12), server_default=text("'info'"))
    accion: Mapped[str] = mapped_column(String(50), index=True)
    entidad: Mapped[str | None] = mapped_column(String(50))
    entidad_id: Mapped[str | None] = mapped_column(String(50))
    detalle: Mapped[dict | None] = mapped_column(JSONB)               # nunca imágenes, audio ni mensajes
    ip: Mapped[str | None] = mapped_column(String(45))
