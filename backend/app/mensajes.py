"""Mensajes de error en español.

FastAPI y Pydantic generan por su cuenta algunos errores en inglés (campo faltante, texto muy corto,
ruta inexistente...). Aquí se traducen. Los mensajes propios de SeñaLink ya están en español.
"""
from typing import Any

HTTP = {
    "Not Found": "No encontrado",
    "Method Not Allowed": "Método no permitido",
    "Not authenticated": "No autenticado",
    "Forbidden": "Acceso prohibido",
    "Unauthorized": "No autorizado",
    "Bad Request": "Petición no válida",
    "Request Entity Too Large": "El contenido enviado es demasiado grande",
}

# Tipo de error de Pydantic -> mensaje (puede usar los valores de ``ctx``)
VALIDACION = {
    "missing": "Este campo es obligatorio",
    "string_too_short": "Debe tener al menos {min_length} carácter(es)",
    "string_too_long": "No puede superar los {max_length} caracteres",
    "string_type": "Debe ser texto",
    "string_pattern_mismatch": "El formato no es válido",
    "int_parsing": "Debe ser un número entero",
    "int_type": "Debe ser un número entero",
    "float_parsing": "Debe ser un número",
    "float_type": "Debe ser un número",
    "finite_number": "Debe ser un número finito",
    "bool_parsing": "Debe ser verdadero o falso",
    "bool_type": "Debe ser verdadero o falso",
    "greater_than": "Debe ser mayor que {gt}",
    "greater_than_equal": "Debe ser mayor o igual a {ge}",
    "less_than": "Debe ser menor que {lt}",
    "less_than_equal": "Debe ser menor o igual a {le}",
    "too_short": "Debe tener al menos {min_length} elemento(s)",
    "too_long": "No puede tener más de {max_length} elementos",
    "list_type": "Debe ser una lista",
    "enum": "Valor no permitido. Valores válidos: {expected}",
    "literal_error": "Valor no permitido. Valores válidos: {expected}",
    "json_invalid": "El cuerpo de la petición no es un JSON válido",
    "model_attributes_type": "Formato de datos no válido",
    "dict_type": "Formato de datos no válido",
    "model_type": "Formato de datos no válido",
    "datetime_parsing": "Fecha u hora no válida",
    "datetime_from_date_parsing": "Fecha u hora no válida",
    "datetime_type": "Fecha u hora no válida",
    "date_parsing": "Fecha no válida",
    "uuid_parsing": "Identificador no válido",
}


def traducir_http(detalle: Any) -> Any:
    return HTTP.get(detalle, detalle) if isinstance(detalle, str) else detalle


def traducir_validacion(errores: list[dict]) -> list[dict]:
    """Devuelve la misma forma que FastAPI (loc, msg, type) pero en español y SIN repetir el dato
    recibido (podría ser una contraseña)."""
    salida = []
    for e in errores:
        tipo, ctx = e.get("type", ""), e.get("ctx") or {}
        if tipo == "value_error":                            # nuestros validadores: ya están en español
            mensaje = str(e.get("msg", "")).removeprefix("Value error, ")
        elif tipo in VALIDACION:
            try:
                mensaje = VALIDACION[tipo].format(**ctx)
            except (KeyError, IndexError):
                mensaje = VALIDACION[tipo].split("{")[0].strip() or "Valor no válido"
        else:
            mensaje = "Valor no válido"
        salida.append({"loc": list(e.get("loc", [])), "msg": mensaje, "type": tipo})
    return salida
