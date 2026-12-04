"""Acciones que quedan en el registro de actividad (RNF-07)."""
import enum


class Nivel(str, enum.Enum):
    INFO = "info"
    ADVERTENCIA = "advertencia"
    ERROR = "error"


class Accion(str, enum.Enum):
    # Acceso (RF-01)
    INICIO_SESION_OK = "inicio_sesion_ok"
    INICIO_SESION_FALLIDO = "inicio_sesion_fallido"
    CUENTA_BLOQUEADA = "cuenta_bloqueada"
    INICIO_SESION_BLOQUEADO = "inicio_sesion_bloqueado"
    CIERRE_SESION = "cierre_sesion"
    SESION_EXPIRADA = "sesion_expirada"
    ACCESO_DENEGADO = "acceso_denegado"
    # Usuarios (RF-11)
    USUARIO_CREADO = "usuario_creado"
    USUARIO_EDITADO = "usuario_editado"
    USUARIO_ESTADO = "usuario_estado_cambiado"
    CONTRASENA_RESTABLECIDA = "contrasena_restablecida"
    # Catálogo (RF-10)
    EXPRESION_CREADA = "expresion_creada"
    EXPRESION_EDITADA = "expresion_editada"
    EXPRESION_ESTADO = "expresion_estado_cambiado"
    RECURSO_CARGADO = "recurso_cargado"
    MUESTRA_AGREGADA = "muestra_agregada"
    MUESTRA_ELIMINADA = "muestra_eliminada"
    LETRA_ACTUALIZADA = "letra_actualizada"
    MODELO_ENTRENADO = "modelo_marcado_entrenado"
    # Errores (RF-02, RF-03, RF-04, RF-09)
    ERROR_RECONOCIMIENTO = "error_reconocimiento"
    ERROR_RECURSO = "error_recurso_visual"
    ERROR_SERVIDOR = "error_servidor"
