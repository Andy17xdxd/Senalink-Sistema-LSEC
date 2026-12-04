"""Validación de archivos por su contenido real (no por la extensión ni el Content-Type que declare el cliente)."""
from .models import TipoRecurso

# mime -> (extensión, tipo de recurso)
FORMATOS = {
    "video/mp4": (".mp4", TipoRecurso.VIDEO),
    "video/webm": (".webm", TipoRecurso.VIDEO),
    "image/gif": (".gif", TipoRecurso.ANIMACION),
    "image/webp": (".webp", TipoRecurso.ANIMACION),
    "image/png": (".png", TipoRecurso.IMAGEN),
    "image/jpeg": (".jpg", TipoRecurso.IMAGEN),
}

# RF-10: expresiones = video o animación. Letras del alfabeto manual: además imágenes.
PERMITIDOS_EXPRESION = {"video/mp4", "video/webm", "image/gif", "image/webp"}
PERMITIDOS_LETRA = set(FORMATOS)


def detectar_mime(datos: bytes) -> str | None:
    if datos.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if datos.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if datos[:4] == b"RIFF" and datos[8:12] == b"WEBP":
        return "image/webp"
    if datos.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if datos[4:8] == b"ftyp":
        return "video/mp4"
    if datos.startswith(b"\x1a\x45\xdf\xa3"):
        return "video/webm"
    return None
