import unittest
from unittest.mock import Mock

from app.services.circuit_breaker import CircuitBreaker, CircuitoAbierto

FALLAS_PARA_ABRIR = 3
SEGUNDOS_ABIERTO = 30


class RelojFalso:
    """Reloj que solo avanza cuando el test lo pide: prueba los tiempos sin esperar."""

    def __init__(self):
        self.segundos = 1000.0

    def __call__(self) -> float:
        return self.segundos

    def avanzar(self, segundos: float) -> None:
        self.segundos += segundos


def llamada_que_falla():
    raise ConnectionError("ms-vehiculos no responde")


def llamada_exitosa():
    return "respuesta"


class CircuitBreakerTestCase(unittest.TestCase):
    """Estados cerrado, abierto y semiabierto del patrón Circuit Breaker."""

    def setUp(self):
        self.reloj = RelojFalso()
        self.circuito = CircuitBreaker("ms-vehiculos", FALLAS_PARA_ABRIR, SEGUNDOS_ABIERTO,
                                       reloj=self.reloj)

    def fallar(self, veces: int) -> None:
        for _ in range(veces):
            with self.assertRaises(ConnectionError):
                self.circuito.llamar(llamada_que_falla)

    def abrir(self) -> None:
        self.fallar(FALLAS_PARA_ABRIR)

    def test_empieza_cerrado(self):
        self.assertEqual(self.circuito.estado, CircuitBreaker.CERRADO)

    def test_cerrado_devuelve_el_resultado_de_la_llamada(self):
        self.assertEqual(self.circuito.llamar(llamada_exitosa), "respuesta")

    def test_cerrado_pasa_los_argumentos(self):
        funcion = Mock(return_value=None)
        self.circuito.llamar(funcion, 10, token="abc")
        funcion.assert_called_once_with(10, token="abc")

    def test_una_falla_propaga_la_excepcion_original(self):
        with self.assertRaises(ConnectionError):
            self.circuito.llamar(llamada_que_falla)

    def test_sigue_cerrado_con_menos_fallas_que_el_limite(self):
        self.fallar(FALLAS_PARA_ABRIR - 1)
        self.assertEqual(self.circuito.estado, CircuitBreaker.CERRADO)

    def test_se_abre_al_llegar_al_limite_de_fallas_seguidas(self):
        self.abrir()
        self.assertEqual(self.circuito.estado, CircuitBreaker.ABIERTO)

    def test_un_exito_reinicia_la_cuenta_de_fallas(self):
        self.fallar(FALLAS_PARA_ABRIR - 1)
        self.circuito.llamar(llamada_exitosa)
        self.fallar(FALLAS_PARA_ABRIR - 1)
        self.assertEqual(self.circuito.estado, CircuitBreaker.CERRADO)

    def test_abierto_rechaza_sin_llamar_al_servicio(self):
        self.abrir()
        funcion = Mock()
        with self.assertRaises(CircuitoAbierto):
            self.circuito.llamar(funcion)
        funcion.assert_not_called()

    def test_sigue_abierto_antes_de_cumplirse_el_tiempo(self):
        self.abrir()
        self.reloj.avanzar(SEGUNDOS_ABIERTO - 1)
        self.assertEqual(self.circuito.estado, CircuitBreaker.ABIERTO)

    def test_pasa_a_semiabierto_cumplido_el_tiempo(self):
        self.abrir()
        self.reloj.avanzar(SEGUNDOS_ABIERTO)
        self.assertEqual(self.circuito.estado, CircuitBreaker.SEMIABIERTO)

    def test_semiabierto_deja_pasar_una_llamada_de_prueba(self):
        self.abrir()
        self.reloj.avanzar(SEGUNDOS_ABIERTO)
        self.assertEqual(self.circuito.llamar(llamada_exitosa), "respuesta")

    def test_semiabierto_con_exito_se_cierra(self):
        self.abrir()
        self.reloj.avanzar(SEGUNDOS_ABIERTO)
        self.circuito.llamar(llamada_exitosa)
        self.assertEqual(self.circuito.estado, CircuitBreaker.CERRADO)

    def test_semiabierto_con_una_falla_vuelve_a_abrirse(self):
        self.abrir()
        self.reloj.avanzar(SEGUNDOS_ABIERTO)
        self.fallar(1)
        self.assertEqual(self.circuito.estado, CircuitBreaker.ABIERTO)

    def test_al_reabrirse_vuelve_a_esperar_el_tiempo_completo(self):
        self.abrir()
        self.reloj.avanzar(SEGUNDOS_ABIERTO)
        self.fallar(1)
        self.reloj.avanzar(SEGUNDOS_ABIERTO - 1)
        self.assertEqual(self.circuito.estado, CircuitBreaker.ABIERTO)

    def test_avisa_en_los_logs_cuando_se_abre(self):
        with self.assertLogs("app.services.circuit_breaker", level="WARNING") as logs:
            self.abrir()
        self.assertIn("ms-vehiculos", logs.output[0])


if __name__ == "__main__":
    unittest.main()
