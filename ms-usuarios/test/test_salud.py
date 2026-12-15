from unittest.mock import patch

from sqlalchemy.exc import OperationalError

from app import db
from caso_base import CasoBase

URL_SALUD = "/api/v1/health"


def base_caida():
    """Simula que la base de datos no acepta conexiones."""
    error = OperationalError("SELECT 1", {}, Exception("conexión rechazada"))
    return patch.object(db.session, "execute", side_effect=error)


class SaludTestCase(CasoBase):
    """Health Check API: estado de la instancia para Docker y el API Gateway."""

    def test_responde_200_sin_token_si_llega_a_la_base(self):
        respuesta = self.cliente_http.get(URL_SALUD)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.get_json()["estado"], "ok")

    def test_responde_503_si_no_llega_a_la_base(self):
        with base_caida():
            respuesta = self.cliente_http.get(URL_SALUD)
        self.assertEqual(respuesta.status_code, 503)

    def test_registra_el_error_si_no_llega_a_la_base(self):
        with base_caida(), self.assertLogs("app.resources.salud_resource", level="ERROR"):
            self.cliente_http.get(URL_SALUD)

    def test_un_chequeo_exitoso_no_llena_los_logs(self):
        with self.assertNoLogs("pedidos", level="INFO"):
            self.cliente_http.get(URL_SALUD)
