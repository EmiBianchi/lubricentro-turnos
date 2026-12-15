import logging

from flask import Blueprint
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app import db

salud_bp = Blueprint("salud", __name__)
registro = logging.getLogger(__name__)


@salud_bp.route("", methods=["GET"])
def consultar_salud():
    """Indica si esta instancia puede atender pedidos (patrón Health Check API).

    Lo consultan Docker (healthcheck) y el API Gateway. Es público y no llama a
    otros microservicios: si lo hiciera, la caída de uno marcaría como enfermos a
    todos los que dependen de él.

    :return: 200 si responde y llega a su base de datos; 503 si no llega.
    """
    try:
        db.session.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        db.session.rollback()
        registro.error("Sin conexión con la base de datos: %s", error)
        return {"estado": "sin conexión con la base de datos"}, 503
    return {"estado": "ok"}, 200
