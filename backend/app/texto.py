"""Normalización de texto para comparar mensajes con el catálogo (RF-09)."""
import re
import unicodedata

_MARCA_ENE = "\ue000"


def normalizar_texto(texto: str) -> str:
    """Minúsculas, sin tildes ni signos, espacios simples. Conserva la ñ.

    "¿Me DUELE la cabeza?" -> "me duele la cabeza"
    """
    t = texto.replace("ñ", _MARCA_ENE).replace("Ñ", _MARCA_ENE)
    t = unicodedata.normalize("NFD", t)
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = t.lower().replace(_MARCA_ENE, "ñ")
    t = re.sub(r"[^0-9a-zñ]+", " ", t)
    return " ".join(t.split())
