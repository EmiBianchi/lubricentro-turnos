import logging
import sys

from caso_base import CasoBase

URL_PROTEGIDA = "/api/v1/usuarios/perfil"


class LogsTestCase(CasoBase):
    """Los logs son un flujo de eventos por la salida estándar."""

    def test_los_logs_salen_por_la_salida_estandar(self):
        manejadores = logging.getLogger().handlers
        self.assertEqual(len(manejadores), 1)
        self.assertIs(manejadores[0].stream, sys.stdout)

    def test_registra_metodo_ruta_y_codigo_de_cada_pedido(self):
        with self.assertLogs("pedidos", level="INFO") as logs:
            self.cliente_http.get(URL_PROTEGIDA)
        self.assertIn(f"GET {URL_PROTEGIDA} 401", logs.output[0])

    def test_un_pedido_rechazado_por_el_cliente_es_informativo(self):
        with self.assertLogs("pedidos", level="INFO") as logs:
            self.cliente_http.get(URL_PROTEGIDA)
        self.assertEqual(logs.records[0].levelno, logging.INFO)

    def test_incluye_el_id_de_pedido_que_envia_el_gateway(self):
        with self.assertLogs("pedidos", level="INFO") as logs:
            self.cliente_http.get(URL_PROTEGIDA, headers={"X-Request-ID": "abc123"})
        self.assertIn("id=abc123", logs.output[0])
