import os

import click
from flask import Flask

from app.services.fabrica import crear_usuario_service


def registrar_comandos(app: Flask) -> None:
    """Registra los comandos de administración ("flask <comando>")."""

    @app.cli.command("crear-admin")
    def crear_admin():
        """Crea los roles y el administrador inicial con los datos del entorno.

        Es un proceso de administración que se ejecuta aparte del servidor web,
        una vez por despliegue (docker compose lo corre antes de levantar la API):
        así arrancar o escalar el servidor nunca modifica datos. Es idempotente:
        repetirlo no duplica roles ni administradores. El admin se crea aquí y no
        por registro público (HU-04), con datos del entorno (RNF-07).
        """
        servicio = crear_usuario_service()
        # Los roles van primero: el registro público necesita el rol "cliente"
        # aunque todavía no se haya configurado el administrador.
        servicio.crear_roles_iniciales()
        email = os.getenv("ADMIN_EMAIL")
        password = os.getenv("ADMIN_PASSWORD")
        if not email or not password:
            raise click.ClickException(
                "Faltan ADMIN_EMAIL o ADMIN_PASSWORD en el entorno: no se creó el administrador.")
        servicio.crear_admin_inicial(os.getenv("ADMIN_NOMBRE", "Administrador"), email, password)
        click.echo(f"Roles y administrador {email} listos.")
