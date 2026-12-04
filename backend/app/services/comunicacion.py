"""Lo que usa el personal durante la conversación: RF-05 (código -> texto) y RF-09 (mensaje -> señas)."""
import re

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Expresion, LetraAlfabeto
from ..schemas import (ElementoDeletreo, ExpresionResueltaOut, RecursoOut, RespuestaVisualOut)
from ..texto import normalizar_texto


def expresion_por_codigo(db: Session, codigo: str) -> Expresion:
    """RF-05: texto asociado a la expresión reconocida. Solo expresiones activas."""
    expresion = db.scalar(select(Expresion).where(Expresion.codigo == codigo.strip().upper(), Expresion.activa.is_(True)))
    if expresion is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La expresión no existe o no está activa")
    return expresion


def respuesta_visual(db: Session, texto: str) -> RespuestaVisualOut:
    """RF-09: busca en el catálogo las expresiones que coinciden con el mensaje (sin distinguir
    mayúsculas, tildes ni signos) y deletrea con el alfabeto manual lo que no esté en el catálogo.

    El mensaje NO se guarda: solo se usa para esta consulta.
    """
    normalizado = normalizar_texto(texto)
    activas = list(db.scalars(select(Expresion).where(Expresion.activa.is_(True))).unique())

    ocupados: list[tuple[int, int]] = []
    encontrados: list[tuple[int, Expresion]] = []
    # Las frases más largas primero: "me duele la cabeza" gana a "me duele".
    for expresion in sorted(activas, key=lambda e: len(e.texto_normalizado), reverse=True):
        patron = rf"(?<!\S){re.escape(expresion.texto_normalizado)}(?!\S)"
        for m in re.finditer(patron, normalizado):
            ini, fin = m.span()
            if any(ini < f and i < fin for i, f in ocupados):
                continue
            ocupados.append((ini, fin))
            encontrados.append((ini, expresion))
    encontrados.sort(key=lambda t: t[0])

    restos, pos = [], 0
    for ini, fin in sorted(ocupados):
        restos.append(normalizado[pos:ini])
        pos = fin
    restos.append(normalizado[pos:])
    no_cubierto = " ".join(" ".join(restos).split())

    deletreo, sin_recurso = None, []
    if no_cubierto:
        letras = {f.letra: f for f in db.scalars(select(LetraAlfabeto)).unique()}
        deletreo = []
        for caracter in no_cubierto:
            if caracter == " ":
                if deletreo and deletreo[-1].tipo != "espacio":
                    deletreo.append(ElementoDeletreo(tipo="espacio"))
                continue
            letra = caracter.upper()
            if not re.fullmatch(r"[A-ZÑ]", letra):      # los números no existen en el alfabeto manual
                continue
            fila = letras.get(letra)
            if fila is None:
                sin_recurso.append(letra)
            deletreo.append(ElementoDeletreo(
                tipo="letra", letra=letra, recurso_id=fila.recurso_id if fila else None,
                recurso_url=f"/api/recursos/{fila.recurso_id}/archivo" if fila else None))

    return RespuestaVisualOut(
        en_catalogo=bool(encontrados), cobertura_completa=not no_cubierto,
        expresiones=[ExpresionResueltaOut(id=e.id, codigo=e.codigo, texto=e.texto, categoria=e.categoria,
                                          recurso=RecursoOut.model_validate(e.recurso)) for _, e in encontrados],
        texto_no_cubierto=no_cubierto or None, deletreo=deletreo,
        letras_sin_recurso=sorted(set(sin_recurso)))
