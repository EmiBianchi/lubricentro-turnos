import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

# En desarrollo local las variables se leen de ms-usuarios/.env; en Docker las define
# docker-compose.yml. load_dotenv no pisa una variable que ya existe en el entorno,
# así que el mismo código sirve en los dos casos (RNF-07).
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

# Datos que cambian de un despliegue a otro. No tienen valor por defecto en el
# código: si falta alguno, el servicio no arranca en lugar de conectarse a un
# lugar equivocado. Clave de configuración de Flask -> variable de entorno.
VARIABLES_OBLIGATORIAS = {
    "SQLALCHEMY_DATABASE_URI": "DATABASE_URL",
    "JWT_SECRET_KEY": "JWT_SECRET_KEY",
}


class ConfiguracionIncompleta(RuntimeError):
    """Falta una variable de entorno obligatoria para arrancar el servicio."""


class Config:
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Una sola variable para la base en todos los entornos: lo que cambia entre
    # desarrollo y producción es su valor, no su nombre.
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")
    # Clave con la que se firman los tokens. ms-vehiculos y ms-turnos usan la
    # misma para validarlos sin consultar a ms-usuarios en cada pedido.
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    # DEBUG, INFO, WARNING o ERROR. Se cambia sin tocar el código.
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(os.getenv("JWT_EXPIRA_MINUTOS", "60")))


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    # Por defecto SQLite en memoria: cada test crea y destruye sus tablas sin
    # depender de Docker (tests rápidos, independientes e inocuos). Con
    # TEST_DATABASE_URL se corren contra PostgreSQL, el mismo motor de producción,
    # usando una base de pruebas aparte porque cada test borra sus tablas al terminar.
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite://")
    # Clave fija para que los tests no dependan del .env de cada máquina.
    JWT_SECRET_KEY = "clave-solo-para-tests-de-al-menos-32-caracteres"
    # Solo advertencias: una línea por pedido taparía el resultado de los tests.
    LOG_LEVEL = "WARNING"


class ProductionConfig(Config):
    DEBUG = False


def factory(entorno: str) -> type[Config]:
    """Devuelve la clase de configuración del entorno indicado.

    :param entorno: "development", "testing" o "production".
    :return: clase de configuración para app.config.from_object.
    """
    configuraciones = {
        "development": DevelopmentConfig,
        "testing": TestingConfig,
        "production": ProductionConfig,
    }
    return configuraciones[entorno]


def verificar_configuracion(config) -> None:
    """Comprueba que estén todas las variables obligatorias.

    :param config: configuración de la aplicación (app.config o un diccionario).
    :raises ConfiguracionIncompleta: con el nombre de cada variable de entorno que falta.
    """
    faltantes = [variable for clave, variable in VARIABLES_OBLIGATORIAS.items()
                 if not config.get(clave)]
    if faltantes:
        raise ConfiguracionIncompleta(
            "Faltan variables de entorno obligatorias: " + ", ".join(faltantes))
