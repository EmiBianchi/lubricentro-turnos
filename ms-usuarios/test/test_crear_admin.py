from caso_base import CasoBase

from app.repository import UsuarioRepository

DATOS_ADMIN = {
    "ADMIN_NOMBRE": "Administrador",
    "ADMIN_EMAIL": "admin@lubricentro.com",
    "ADMIN_PASSWORD": "admin123",
}
SIN_DATOS_ADMIN = {"ADMIN_EMAIL": None, "ADMIN_PASSWORD": None}


class CrearAdminTestCase(CasoBase):
    """Comando "flask crear-admin": proceso de administración separado de la API."""

    def ejecutar(self, entorno: dict):
        """Ejecuta el comando con esas variables de entorno (None la quita).

        :return: resultado de la ejecución (exit_code y output).
        """
        return self.app.test_cli_runner().invoke(args=["crear-admin"], env=entorno)

    def test_termina_sin_errores(self):
        self.assertEqual(self.ejecutar(DATOS_ADMIN).exit_code, 0)

    def test_el_admin_creado_accede_a_funciones_de_admin(self):
        self.ejecutar(DATOS_ADMIN)
        encabezado = self.encabezado_con_token("admin@lubricentro.com", "admin123")
        respuesta = self.cliente_http.get("/api/v1/usuarios", headers=encabezado)
        self.assertEqual(respuesta.status_code, 200)

    def test_ejecutarlo_dos_veces_no_duplica_el_admin(self):
        self.ejecutar(DATOS_ADMIN)
        self.assertEqual(self.ejecutar(DATOS_ADMIN).exit_code, 0)
        self.assertEqual(len(UsuarioRepository().listar()), 1)

    def test_sin_datos_del_admin_falla_e_indica_que_falta(self):
        resultado = self.ejecutar(SIN_DATOS_ADMIN)
        self.assertNotEqual(resultado.exit_code, 0)
        self.assertIn("ADMIN_EMAIL", resultado.output)

    def test_sin_datos_del_admin_no_crea_usuarios(self):
        self.ejecutar(SIN_DATOS_ADMIN)
        self.assertEqual(UsuarioRepository().listar(), [])
