"""Crea (o confirma) el primer administrador. Sin él nadie puede entrar al sistema.

Uso (desde la carpeta del proyecto, con el entorno virtual activo y la base migrada):

    python -m scripts.crear_admin --usuario admin@uce.edu.ec --nombre "Nombre Apellido"

La contraseña se pide por teclado (no se muestra) o se toma de la variable ADMIN_PASSWORD.
"""
import argparse
import getpass
import os
import sys

from sqlalchemy import select

from app.acciones import Accion
from app.database import SessionLocal
from app.models import RolUsuario, Usuario
from app.schemas import validar_password, validar_usuario
from app.security import hash_password
from app.services import auditoria


def main() -> int:
    parser = argparse.ArgumentParser(description="Crear el administrador inicial de SeñaLink")
    parser.add_argument("--usuario", required=True, help="usuario o correo")
    parser.add_argument("--nombre", required=True, help="nombre completo")
    args = parser.parse_args()

    try:
        usuario = validar_usuario(args.usuario)
        clave = os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Contraseña del administrador: ")
        validar_password(clave)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    with SessionLocal() as db:
        if db.scalar(select(Usuario.id).where(Usuario.usuario == usuario)):
            print(f"Ya existe el usuario {usuario}; no se hizo ningún cambio.")
            return 0
        admin = Usuario(nombre_completo=" ".join(args.nombre.split()), usuario=usuario,
                        rol=RolUsuario.ADMINISTRADOR, password_hash=hash_password(clave))
        db.add(admin)
        db.flush()
        auditoria.registrar(db, Accion.USUARIO_CREADO, usuario_id=admin.id, entidad="usuario",
                            entidad_id=admin.id, detalle={"rol": "administrador", "origen": "script crear_admin"})
        db.commit()
    print(f"Administrador creado: {usuario}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
