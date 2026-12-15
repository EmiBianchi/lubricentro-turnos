import logging
import sys
import time

from flask import Flask, g, request
from flask.logging import default_handler

# Logger de los pedidos HTTP: separado del de la aplicación para poder filtrarlo.
registro_pedidos = logging.getLogger("pedidos")

RUTA_SALUD = "/api/v1/health"


def configurar_logs(app: Flask, servicio: str) -> None:
    """Envía todos los logs a la salida estándar con un formato común.

    El servicio no elige archivos ni rota logs: Docker captura la salida estándar
    de cada contenedor y "docker compose logs" muestra los tres microservicios
    juntos. El nombre del servicio en cada línea permite distinguirlos.

    :param servicio: nombre que identifica al microservicio en cada línea.
    """
    salida = logging.StreamHandler(sys.stdout)
    salida.setFormatter(logging.Formatter(
        f"%(asctime)s %(levelname)s [{servicio}] %(name)s: %(message)s"))
    raiz = logging.getLogger()
    # Reemplaza (no agrega) handlers: create_app se llama una vez por test y no
    # deben acumularse salidas repetidas.
    raiz.handlers = [salida]
    raiz.setLevel(app.config["LOG_LEVEL"])
    # Sin el handler propio de Flask, sus errores salen con el mismo formato y
    # no duplicados por la salida de errores.
    app.logger.removeHandler(default_handler)

    @app.before_request
    def iniciar_cronometro():
        g.inicio_pedido = time.perf_counter()

    @app.after_request
    def registrar_pedido(respuesta):
        # Docker consulta la salud cada pocos segundos: solo interesa cuando falla.
        if request.path == RUTA_SALUD and respuesta.status_code == 200:
            return respuesta
        duracion_ms = (time.perf_counter() - g.get("inicio_pedido", time.perf_counter())) * 1000
        # 5xx es una falla del sistema (propia o de otro servicio); 4xx es un
        # pedido inválido del cliente y no requiere atención.
        nivel = logging.ERROR if respuesta.status_code >= 500 else logging.INFO
        # X-Request-ID lo agrega el API Gateway: con el mismo id se sigue un pedido
        # en los logs de todos los servicios que atravesó.
        registro_pedidos.log(nivel, "%s %s %s %.0f ms id=%s", request.method, request.path,
                             respuesta.status_code, duracion_ms,
                             request.headers.get("X-Request-ID", "-"))
        return respuesta
