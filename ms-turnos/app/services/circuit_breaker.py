import logging
import time
from collections.abc import Callable

registro = logging.getLogger(__name__)


class CircuitoAbierto(Exception):
    """El circuito está abierto: el servicio remoto no se consulta."""


class CircuitBreaker:
    """Corta las llamadas a un servicio remoto que está fallando (patrón Circuit Breaker).

    - Cerrado: las llamadas pasan y se cuentan las fallas seguidas.
    - Abierto: tras `fallas_para_abrir` fallas seguidas rechaza al instante, sin
      esperar el timeout de un servicio que ya se sabe caído. Así un servicio caído
      no deja a los pedidos esperando ni ocupa los procesos de quien lo llama.
    - Semiabierto: pasados `segundos_abierto`, deja pasar una llamada de prueba. Si
      sale bien el circuito se cierra; si falla, vuelve a abrirse.

    El estado vive en memoria del proceso: con varios workers, cada uno tiene su
    propio circuito y lo abre por su cuenta.
    """

    CERRADO = "cerrado"
    ABIERTO = "abierto"
    SEMIABIERTO = "semiabierto"

    def __init__(self, nombre: str, fallas_para_abrir: int, segundos_abierto: float,
                 reloj: Callable[[], float] = time.monotonic):
        """
        :param nombre: servicio protegido; aparece en los logs.
        :param reloj: fuente de segundos. monotonic no retrocede si se ajusta la hora
            del sistema; los tests inyectan un reloj que avanza a voluntad.
        """
        self._nombre = nombre
        self._fallas_para_abrir = fallas_para_abrir
        self._segundos_abierto = segundos_abierto
        self._reloj = reloj
        self._abierto = False
        self._abierto_desde = 0.0
        self._fallas_seguidas = 0

    @property
    def estado(self) -> str:
        """:return: CERRADO, ABIERTO o SEMIABIERTO."""
        if not self._abierto:
            return self.CERRADO
        if self._reloj() - self._abierto_desde >= self._segundos_abierto:
            return self.SEMIABIERTO
        return self.ABIERTO

    def llamar(self, funcion: Callable, *args, **kwargs):
        """Ejecuta la llamada al servicio remoto si el circuito lo permite.

        :return: lo que devuelve la función.
        :raises CircuitoAbierto: si el circuito está abierto (la función no se ejecuta).
        :raises Exception: la misma excepción de la función, después de contarla como falla.
        """
        if self.estado == self.ABIERTO:
            raise CircuitoAbierto(f"{self._nombre} no se consulta: falló {self._fallas_seguidas} "
                                  "veces seguidas.")
        try:
            resultado = funcion(*args, **kwargs)
        except Exception:
            self._registrar_falla()
            raise
        self._registrar_exito()
        return resultado

    def _registrar_falla(self) -> None:
        self._fallas_seguidas += 1
        # En semiabierto basta una falla: la llamada de prueba confirmó que sigue caído.
        if self.estado == self.SEMIABIERTO or self._fallas_seguidas >= self._fallas_para_abrir:
            self._abierto = True
            self._abierto_desde = self._reloj()
            registro.warning("Circuito de %s abierto tras %s fallas seguidas: se reintenta en %s s.",
                             self._nombre, self._fallas_seguidas, self._segundos_abierto)

    def _registrar_exito(self) -> None:
        if self._abierto:
            registro.info("Circuito de %s cerrado: el servicio volvió a responder.", self._nombre)
        self._abierto = False
        self._fallas_seguidas = 0
