import logging
from abc import ABC, abstractmethod

import requests

from app.services.circuit_breaker import CircuitBreaker, CircuitoAbierto
from app.services.excepciones import ServicioVehiculosNoDisponible

registro = logging.getLogger(__name__)


class ClienteVehiculos(ABC):
    """Acceso a los vehículos de ms-vehiculos. TurnoService depende de esta
    abstracción: en los tests se reemplaza sin levantar ms-vehiculos."""

    @abstractmethod
    def obtener_vehiculo(self, vehiculo_id: int, token: str) -> dict | None:
        """Busca un vehículo activo del cliente dueño del token.

        :param token: JWT del cliente, sin el prefijo "Bearer".
        :return: el vehículo (id, patente, tipo, ...) o None si el cliente no lo tiene.
        :raises ServicioVehiculosNoDisponible: si ms-vehiculos no responde correctamente.
        """


class ClienteVehiculosHTTP(ClienteVehiculos):
    """Consulta a ms-vehiculos por HTTP y JSON (RNF-09)."""

    # Sin límite, un ms-vehiculos colgado dejaría la reserva esperando para siempre.
    TIEMPO_ESPERA_SEGUNDOS = 5

    def __init__(self, url_base: str):
        self._url_base = url_base.rstrip("/")

    def obtener_vehiculo(self, vehiculo_id: int, token: str) -> dict | None:
        # Se reenvía el token del cliente y se busca en SU listado: ms-vehiculos solo
        # devuelve vehículos activos del dueño del token, así que propiedad y baja
        # lógica se validan donde viven esos datos (RNF-01) y sin agregarle endpoints.
        try:
            respuesta = requests.get(
                f"{self._url_base}/api/v1/vehiculos",
                headers={"Authorization": f"Bearer {token}"},
                timeout=self.TIEMPO_ESPERA_SEGUNDOS,
            )
            respuesta.raise_for_status()
        except requests.RequestException as error:
            registro.warning("ms-vehiculos no respondió correctamente: %s", error)
            raise ServicioVehiculosNoDisponible() from error
        return next((vehiculo for vehiculo in respuesta.json() if vehiculo["id"] == vehiculo_id),
                    None)


class ClienteVehiculosProtegido(ClienteVehiculos):
    """Agrega un Circuit Breaker a cualquier ClienteVehiculos (patrón Decorator).

    Envuelve al cliente HTTP sin modificarlo, y TurnoService sigue recibiendo la
    misma abstracción: no se entera de si la consulta está protegida o no.
    """

    def __init__(self, cliente: ClienteVehiculos, circuito: CircuitBreaker):
        self._cliente = cliente
        self._circuito = circuito

    def obtener_vehiculo(self, vehiculo_id: int, token: str) -> dict | None:
        try:
            return self._circuito.llamar(self._cliente.obtener_vehiculo, vehiculo_id, token)
        except CircuitoAbierto as error:
            # Para el cliente es el mismo caso que un timeout (503), pero sin la espera.
            raise ServicioVehiculosNoDisponible() from error
