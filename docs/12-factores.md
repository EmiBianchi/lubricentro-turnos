# The Twelve-Factor App

Referencia: [12factor.net/es](https://12factor.net/es/). Son 12 reglas para que una aplicación se
pueda desplegar, escalar y mantener sin sorpresas. Esta tabla indica cómo cumple cada una el sistema
y dónde verlo.

| # | Factor | En pocas palabras | Cómo se cumple | Dónde verlo |
|---|---|---|---|---|
| I | Código base | Un repositorio, muchos despliegues | Un solo repositorio en GitHub; el mismo código corre en la computadora y en Docker. | Este repositorio |
| II | Dependencias | Declararlas todas, con versión exacta | Cada microservicio declara sus librerías con versión exacta (`==`) en su `requirements.txt` y las aísla en un entorno virtual o en su imagen Docker. | `ms-*/requirements.txt`, `scripts/fijar_versiones.py` |
| III | Configuración | La configuración vive en el entorno, no en el código | Base, claves y direcciones salen de variables de entorno (`DATABASE_URL`, `JWT_SECRET_KEY`, `VEHICULOS_URL`). Sin valores por defecto: si falta una, el servicio no arranca y dice cuál. | `app/config/config.py`, `test_configuracion.py` |
| IV | Servicios de apoyo | La base es un recurso conectado por URL | PostgreSQL se conecta con `DATABASE_URL`: cambiar de servidor es cambiar esa variable, sin tocar el código. | `docker-compose.yml` |
| V | Construir, distribuir, ejecutar | Tres etapas separadas | **Construir**: `docker compose build` crea la imagen. **Distribuir**: imagen + variables del `.env`, más las migraciones (`*-migraciones`). **Ejecutar**: el contenedor solo levanta Gunicorn; no compila ni migra al arrancar. | `Dockerfile`, `docker-compose.yml` |
| VI | Procesos | Sin estado guardado en memoria | Los servicios no guardan sesiones: el usuario viaja en el token JWT y los datos en PostgreSQL. Dos procesos distintos pueden atender pedidos seguidos del mismo cliente. Lo único en memoria es el estado del Circuit Breaker, que no es un dato del negocio: cada proceso lleva el suyo. | `auth_service.py`, `autorizacion.py` |
| VII | Asignación de puertos | El servicio publica su propio puerto | Gunicorn escucha en el puerto de la variable `PUERTO`; el gateway publica el 8080. | `Dockerfile`, `docker/nginx/nginx.conf` |
| VIII | Concurrencia | Escalar agregando procesos | Gunicorn levanta `WEB_CONCURRENCY` procesos por contenedor, y cada servicio se escala con `docker compose up -d --scale ms-vehiculos=2`. Dos reservas simultáneas no pisan el mismo box por la restricción única de la base (RNF-02). | `Dockerfile`, `docker-compose.yml` |
| IX | Desechabilidad | Arrancar rápido y apagarse ordenadamente | El arranque no migra ni carga datos (eso lo hacen los procesos de administración). Ante `docker compose stop`, Gunicorn recibe SIGTERM, termina los pedidos en curso y sale. Si un proceso se cae, `restart: unless-stopped` lo vuelve a levantar. | `Dockerfile`, `docker-compose.yml` |
| X | Paridad desarrollo/producción | Desarrollo lo más parecido a producción | Se desarrolla con el mismo `docker-compose.yml`, la misma imagen y el mismo PostgreSQL 16 que en producción. Los tests usan SQLite por velocidad, pero también corren contra PostgreSQL definiendo `TEST_DATABASE_URL` (ver abajo). | `docker-compose.yml`, `config.py` |
| XI | Logs | Los logs son un flujo de eventos | Cada servicio escribe en la salida estándar con un formato común (fecha, nivel, servicio, mensaje) y una línea por pedido. No maneja archivos: Docker los junta y se leen con `docker compose logs`. | `app/config/logs.py`, `test_logs.py` |
| XII | Procesos de administración | Tareas únicas, aparte de la app | Migraciones (`flask db upgrade`) y carga del administrador (`flask crear-admin`) son procesos que se ejecutan una vez con la misma imagen y configuración, y terminan. | `ms-usuarios/app/resources/comandos.py`, servicios `*-migraciones` |

## Cómo comprobar cada factor

Con el sistema levantado (`docker compose up -d --build`) y en la terminal CMD, en la raíz del repositorio:

| Factor | Comando | Qué se ve |
|---|---|---|
| III | Borrar `JWT_SECRET_KEY` del `.env` y ejecutar `docker compose up -d` | Docker no arranca y avisa `Falta JWT_SECRET_KEY en el .env` |
| V y XII | `docker compose ps -a` | Los servicios `*-migraciones` en estado `Exited (0)`: corrieron una vez y terminaron |
| XII | `docker compose run --rm ms-usuarios flask crear-admin` | Ejecuta el proceso de administración a mano; repetirlo no duplica el admin |
| VIII | `docker compose up -d --scale ms-vehiculos=2` y luego `docker compose restart api-gateway` | Dos contenedores de ms-vehiculos atendiendo pedidos |
| IX | `docker compose stop ms-turnos` | En `docker compose logs ms-turnos` se ve el apagado ordenado de Gunicorn |
| XI | `docker compose logs -f` | Las líneas de los tres servicios juntas, con el mismo formato |

## Tests contra PostgreSQL (factor X, opcional)

1. Crear una base de pruebas (una sola vez; los tests borran sus tablas al terminar, por eso no se usa la base real):

   ```cmd
   docker compose exec postgres createdb -U lubricentro turnos_test_db
   ```

2. Ejecutar los tests dentro del contenedor, apuntando a esa base:

   ```cmd
   docker compose run --rm -e TEST_DATABASE_URL=postgresql+psycopg2://lubricentro:lubricentro1234@postgresql_servidor:5432/turnos_test_db ms-turnos python -m unittest discover -s test
   ```

   (Usar el usuario y la contraseña del `.env`. Lo mismo para ms-usuarios y ms-vehiculos con su propia base de pruebas).
