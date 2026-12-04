"""Guardado de recursos visuales (RF-10): el archivo va a disco y sus datos a la base."""
import hashlib
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from ..config import get_settings
from ..formatos import FORMATOS, detectar_mime
from ..models import RecursoVisual


def _extensiones(permitidos: set[str]) -> str:
    return ", ".join(sorted(FORMATOS[m][0] for m in permitidos))


def guardar_recurso(db: Session, archivo: UploadFile, permitidos: set[str],
                    creado_por_id: int | None) -> RecursoVisual:
    """Valida el archivo por su contenido, lo guarda en STORAGE_DIR y crea la fila en ``recurso_visual``.

    Si más tarde la transacción falla, quien llama debe usar ``borrar_archivo`` para no dejar huérfanos.
    """
    s = get_settings()
    datos = archivo.file.read(s.max_recurso_bytes + 1)
    if not datos:
        raise HTTPException(422, "El archivo está vacío")
    if len(datos) > s.max_recurso_bytes:
        raise HTTPException(413,
                            f"El archivo supera el máximo de {s.max_recurso_mb} MB")
    mime = detectar_mime(datos)
    if mime not in permitidos:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                            f"Formato no permitido. Formatos válidos: {_extensiones(permitidos)}")

    extension, tipo = FORMATOS[mime]
    sha = hashlib.sha256(datos).hexdigest()
    relativa = f"recursos/{sha[:2]}/{uuid.uuid4().hex}{extension}"
    destino = s.storage_dir / relativa
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(datos)

    nombre = Path(archivo.filename or "archivo").name[:255] or "archivo"
    recurso = RecursoVisual(tipo=tipo, nombre_original=nombre, ruta=relativa, mime_type=mime,
                            tamano_bytes=len(datos), sha256=sha, creado_por_id=creado_por_id)
    db.add(recurso)
    db.flush()
    return recurso


def borrar_archivo(recurso: RecursoVisual | None) -> None:
    if recurso is not None:
        (get_settings().storage_dir / recurso.ruta).unlink(missing_ok=True)
