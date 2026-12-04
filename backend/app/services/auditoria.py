"""Registro de actividad (RNF-07): quién hizo qué y cuándo.

Regla de oro: aquí NUNCA se guardan imágenes, audio, mensajes de pacientes ni contraseñas.
"""
from sqlalchemy.orm import Session

from ..acciones import Accion, Nivel
from ..models import RegistroActividad

# Si por error alguien intenta guardar uno de estos datos en ``detalle``, se descarta.
_CLAVES_PROHIBIDAS = {"password", "contrasena", "nueva_contrasena", "clave", "token", "mensaje",
                      "texto_mensaje", "imagen", "audio", "video", "secuencia", "fotogramas"}


def _limpiar(detalle: dict | None) -> dict | None:
    if not detalle:
        return None
    return {k: v for k, v in detalle.items() if k.lower() not in _CLAVES_PROHIBIDAS}


def registrar(db: Session, accion: Accion, *, usuario_id: int | None = None,
              usuario_texto: str | None = None, nivel: Nivel = Nivel.INFO,
              entidad: str | None = None, entidad_id: int | str | None = None,
              detalle: dict | None = None, ip: str | None = None, commit: bool = False) -> RegistroActividad:
    """Agrega una fila a la bitácora. Con ``commit=True`` queda guardada aunque la petición falle después."""
    fila = RegistroActividad(
        accion=accion.value, nivel=nivel.value, usuario_id=usuario_id,
        usuario_texto=(usuario_texto or None) and usuario_texto[:150],
        entidad=entidad, entidad_id=None if entidad_id is None else str(entidad_id),
        detalle=_limpiar(detalle), ip=ip)
    db.add(fila)
    if commit:
        db.commit()
    else:
        db.flush()
    return fila
