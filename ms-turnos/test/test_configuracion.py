import unittest
from unittest.mock import patch

from app import create_app
from app.config import ConfiguracionIncompleta, verificar_configuracion
from app.config.config import ProductionConfig

CONFIGURACION_COMPLETA = {"SQLALCHEMY_DATABASE_URI": "sqlite://", "JWT_SECRET_KEY": "clave", "VEHICULOS_URL": "http://ms-vehiculos:5002"}


class ConfiguracionTestCase(unittest.TestCase):
    """La configuración de despliegue sale del entorno y nunca de valores por defecto."""

    def test_configuracion_completa_no_lanza_error(self):
        verificar_configuracion(CONFIGURACION_COMPLETA)

    def test_sin_base_de_datos_nombra_la_variable_que_falta(self):
        config = {**CONFIGURACION_COMPLETA, "SQLALCHEMY_DATABASE_URI": None}
        with self.assertRaises(ConfiguracionIncompleta) as error:
            verificar_configuracion(config)
        self.assertIn("DATABASE_URL", str(error.exception))

    def test_valor_vacio_cuenta_como_faltante(self):
        config = {**CONFIGURACION_COMPLETA, "JWT_SECRET_KEY": ""}
        with self.assertRaises(ConfiguracionIncompleta) as error:
            verificar_configuracion(config)
        self.assertIn("JWT_SECRET_KEY", str(error.exception))

    def test_informa_todas_las_variables_que_faltan(self):
        with self.assertRaises(ConfiguracionIncompleta) as error:
            verificar_configuracion({})
        for variable in ("DATABASE_URL", "JWT_SECRET_KEY", "VEHICULOS_URL"):
            self.assertIn(variable, str(error.exception))

    def test_la_app_no_arranca_sin_base_de_datos(self):
        with (patch.object(ProductionConfig, "SQLALCHEMY_DATABASE_URI", None),
              patch.object(ProductionConfig, "JWT_SECRET_KEY", "clave"),
              patch.object(ProductionConfig, "VEHICULOS_URL", "http://ms-vehiculos:5002"),
              self.assertRaises(ConfiguracionIncompleta) as error):
            create_app("production")
        self.assertIn("DATABASE_URL", str(error.exception))


if __name__ == "__main__":
    unittest.main()
