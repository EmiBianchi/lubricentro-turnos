from flask import Flask

from app import jwt
from app.resources.auth_resource import auth_bp
from app.resources.autorizacion import registrar_manejadores_jwt
from app.resources.comandos import registrar_comandos
from app.resources.manejo_errores import registrar_manejadores_errores
from app.resources.salud_resource import salud_bp
from app.resources.usuario_resource import usuario_bp

PREFIJO_API = "/api/v1"


def registrar_recursos(app: Flask) -> None:
    """Registra los endpoints, los comandos de administración y los manejadores de errores."""
    app.register_blueprint(usuario_bp, url_prefix=f"{PREFIJO_API}/usuarios")
    app.register_blueprint(auth_bp, url_prefix=f"{PREFIJO_API}/auth")
    app.register_blueprint(salud_bp, url_prefix=f"{PREFIJO_API}/health")
    registrar_manejadores_errores(app)
    registrar_manejadores_jwt(jwt)
    registrar_comandos(app)
