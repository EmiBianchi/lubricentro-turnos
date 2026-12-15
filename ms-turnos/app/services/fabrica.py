"""Armado de servicios con sus dependencias concretas (patrón Factory).

Es el único lugar que elige las implementaciones reales; los servicios solo
conocen lo que reciben por constructor.
"""
from flask import current_app

from app.repository import OcupacionRepository, TurnoRepository
from app.services.circuit_breaker import CircuitBreaker
from app.services.cliente_vehiculos import ClienteVehiculosHTTP, ClienteVehiculosProtegido
from app.services.grilla_horaria import GrillaHoraria
from app.services.reglas_reserva import FabricaReglas
from app.services.reloj import Reloj
from app.services.turno_service import TurnoService


def crear_turno_service() -> TurnoService:
    return TurnoService(
        TurnoRepository(),
        OcupacionRepository(),
        ClienteVehiculosProtegido(ClienteVehiculosHTTP(current_app.config["VEHICULOS_URL"]),
                                  _circuito_ms_vehiculos()),
        GrillaHoraria(),
        FabricaReglas(),
        Reloj(),
    )


def _circuito_ms_vehiculos() -> CircuitBreaker:
    # TurnoService se arma en cada pedido, pero el circuito tiene que recordar las
    # fallas entre pedidos: se crea uno solo por aplicación y se reutiliza.
    if "circuito_ms_vehiculos" not in current_app.extensions:
        current_app.extensions["circuito_ms_vehiculos"] = CircuitBreaker(
            "ms-vehiculos",
            current_app.config["VEHICULOS_FALLAS_PARA_ABRIR"],
            current_app.config["VEHICULOS_SEGUNDOS_ABIERTO"],
        )
    return current_app.extensions["circuito_ms_vehiculos"]
