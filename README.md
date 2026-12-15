# Sistema de Turnos para Lubricentro

Proyecto de la materia **Desarrollo de Software**.

Sistema de gestión de turnos para un lubricentro con 2 boxes, desarrollado
con arquitectura de **microservicios**, metodología **TDD**, principios
**SOLID, DRY, KISS y YAGNI**, patrones de microservicios y los **12 factores**.

| Tema | Documento |
|---|---|
| Patrones de microservicios (API Gateway, Circuit Breaker, Health Check, ...) | [docs/patrones-microservicios.md](docs/patrones-microservicios.md) |
| Cumplimiento de los 12 factores, factor por factor | [docs/12-factores.md](docs/12-factores.md) |
| Dónde se aplica TDD, DRY, KISS, SOLID y YAGNI | [docs/principios.md](docs/principios.md) |

## Microservicios

| Servicio      | Responsabilidad                              | Puerto interno | Base de datos  |
|---------------|----------------------------------------------|----------------|----------------|
| api-gateway   | Único punto de entrada; deriva cada ruta     | 8080 (público) | —              |
| ms-usuarios   | Registro, login (JWT) y roles                | 5001           | `usuarios_db`  |
| ms-vehiculos  | Vehículos de cada cliente                    | 5002           | `vehiculos_db` |
| ms-turnos     | Disponibilidad, reserva y cancelación        | 5003           | `turnos_db`    |

- El cliente solo habla con el **API Gateway** (`http://localhost:8080`); los microservicios no publican puertos.
- Cada microservicio tiene su propia base de datos dentro de un único servidor PostgreSQL.
- ms-usuarios emite el token JWT; ms-vehiculos y ms-turnos lo verifican con la misma clave, sin consultar a ms-usuarios.
- Al reservar, ms-turnos le consulta por HTTP a ms-vehiculos si el vehículo pertenece al cliente y de qué tipo es.
  La consulta está protegida por un **Circuit Breaker**: si ms-vehiculos falla 3 veces seguidas, ms-turnos responde 503 al instante durante 30 s.
- Cada servicio expone `GET /api/v1/health` (Health Check), escribe sus logs en la salida estándar y corre con Gunicorn.

Diagrama de despliegue: [docs/despliegue.puml](docs/despliegue.puml).

## Reglas de negocio

- Atención de lunes a sábado.
- Turnos de 30 minutos: mañana de 8:00 a 12:30 (último turno) y tarde de 16:30 a 20:00 (último turno).
- 2 boxes disponibles; el sistema asigna el box automáticamente.
- Los camiones solo reservan a las 8:00 o 16:30 y ocupan un box toda la franja.
- Los turnos cancelados y los vehículos dados de baja no se borran (baja lógica).

## Tecnologías

Python 3.12, Flask, SQLAlchemy, Flask-Migrate, Marshmallow, Flask-JWT-Extended, Gunicorn, PostgreSQL 16, nginx (API Gateway), Docker.

## Estructura del repositorio

```
lubricentro-turnos/
├── docker-compose.yml        # Sistema completo: base, migraciones, 3 microservicios y gateway
├── .env.example              # Variables para docker-compose.yml
├── docker/postgres/          # Base de datos (también se puede levantar sola)
├── docker/nginx/             # Configuración del API Gateway
├── docs/                     # Requerimientos, historias, patrones, 12 factores y diagramas
├── scripts/                  # Verificación de la integración y fijado de versiones
├── ms-usuarios/              # Cada microservicio: app/, test/, migrations/,
├── ms-vehiculos/             #   Dockerfile, requirements.txt y .env.example
└── ms-turnos/
```

## Requisitos previos

| Herramienta    | Para qué                                     | Cómo verificar           |
|----------------|----------------------------------------------|--------------------------|
| Git            | Clonar el repositorio                        | `git --version`          |
| Docker Desktop | Levantar la base y los microservicios        | `docker compose version` |
| Python 3.10 o superior | Ejecutar los tests y el script de verificación | `python --version` |
| VS Code (opcional) | Editor; extensiones Python, Docker y PlantUML | —                   |

Docker Desktop tiene que estar **abierto** (ícono de la ballena sin errores) antes de usar cualquier comando `docker`.
Los puertos 8080 (API Gateway) y 5433 (PostgreSQL) de la computadora deben estar libres.

## Cómo levantar el sistema (Docker)

Los comandos son para la terminal **CMD** de Windows y se ejecutan en la carpeta raíz del repositorio.

1. Clonar el repositorio y entrar a la carpeta:

   ```cmd
   git clone https://github.com/EmiBianchi/lubricentro-turnos.git
   cd lubricentro-turnos
   ```

2. Crear el archivo de configuración a partir del ejemplo:

   ```cmd
   copy .env.example .env
   ```

   Abrir `.env` y completar `JWT_SECRET_KEY` y `ADMIN_PASSWORD`. Para generar una clave segura:

   ```cmd
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

   Si ya se usó `docker/postgres`, `POSTGRES_USER` y `POSTGRES_PASSWORD` deben ser los mismos de `docker/postgres/.env`.

3. Si la base de desarrollo (`docker/postgres`) está encendida, apagarla: usan el mismo contenedor y no pueden estar las dos a la vez.

   ```cmd
   cd docker\postgres
   docker compose down
   cd ..\..
   ```

4. Construir las imágenes y levantar todo en segundo plano:

   ```cmd
   docker compose up -d --build
   ```

   La primera vez tarda unos minutos (descarga Python, PostgreSQL y nginx e instala las librerías).
   El orden lo resuelve Docker: primero la base; después los procesos `*-migraciones`, que aplican las
   migraciones (y en ms-usuarios crean los roles y el administrador del `.env`) y terminan; recién entonces
   arrancan los microservicios y, cuando los tres están sanos, el API Gateway.

5. Comprobar que la base y los 3 microservicios estén `healthy` y el gateway `running`:

   ```cmd
   docker compose ps
   ```

   Con `docker compose ps -a` también se ven los 3 procesos de migración en estado `Exited (0)` (terminaron bien).

6. Verificar que los microservicios se comuniquen entre sí:

   ```cmd
   python scripts\verificar_integracion.py
   ```

   Consulta el health check de los tres servicios y, a través del gateway, registra un cliente, inicia sesión,
   carga un vehículo y reserva un turno. La reserva solo funciona si ms-turnos
   consigue los datos del vehículo desde ms-vehiculos. Al final cancela el turno y da de baja el vehículo de prueba.
   Debe terminar con: `Integración verificada: ms-turnos se comunica correctamente con ms-vehiculos.`

### Comandos útiles

| Acción                                   | Comando                                  |
|------------------------------------------|------------------------------------------|
| Ver los logs de todos los servicios      | `docker compose logs -f`                 |
| Ver los logs de un servicio              | `docker compose logs -f ms-turnos`       |
| Estado de un servicio (health check)     | Abrir `http://localhost:8080/api/v1/health/turnos` en el navegador |
| Detener todo (conserva los datos)        | `docker compose down`                    |
| Volver a levantar tras cambiar el código | `docker compose up -d --build`           |
| Detener un solo servicio                 | `docker compose stop ms-vehiculos`       |
| Escalar un servicio a 2 instancias       | `docker compose up -d --scale ms-vehiculos=2` y después `docker compose restart api-gateway` |
| Crear el administrador a mano            | `docker compose run --rm ms-usuarios flask crear-admin` |

Para ver el Circuit Breaker: con el sistema levantado, `docker compose stop ms-vehiculos` y reservar un turno
varias veces. Las primeras respuestas 503 tardan unos segundos; después de 3 fallas seguidas el 503 es inmediato
y en `docker compose logs ms-turnos` aparece `Circuito de ms-vehiculos abierto`. Cada proceso de Gunicorn tiene
su propio circuito, así que con 2 procesos pueden hacer falta hasta 6 intentos. Con `docker compose start ms-vehiculos`,
pasados 30 s las reservas vuelven a funcionar.

Los datos quedan en `docker/postgres/data` y sobreviven a `docker compose down`. Para empezar con la base vacía,
detener todo y borrar esa carpeta.

### Desarrollo diario

El desarrollo usa el mismo `docker-compose.yml`, las mismas imágenes y la misma versión de PostgreSQL que
producción (factor X): tras cambiar el código, `docker compose up -d --build`.

Para depurar un microservicio con el servidor de Flask (recarga automática) se puede levantar solo la base
con `docker/postgres` y, en la carpeta del microservicio, con su propio `.env` (copiado de su `.env.example`)
y el entorno virtual activado:

```cmd
flask db upgrade
flask crear-admin
python app.py
```

(`flask crear-admin` solo en ms-usuarios; ver el apartado de tests para crear el entorno virtual).

## Cómo ejecutar los tests

Los tests usan SQLite en memoria y simulan a ms-vehiculos: **no necesitan Docker** ni el sistema levantado.

1. Crear y activar el entorno virtual (una sola vez, en la raíz del repositorio; se comparte entre los tres microservicios):

   ```cmd
   python -m venv venv
   venv\Scripts\activate
   pip install -r ms-usuarios\requirements.txt -r ms-vehiculos\requirements.txt -r ms-turnos\requirements.txt
   ```

   En cada terminal nueva basta con `venv\Scripts\activate` (aparece `(venv)` al inicio de la línea).

2. Ejecutar los tests de cada microservicio desde su carpeta:

   ```cmd
   cd ms-usuarios
   python -m unittest discover -s test -v
   cd ..\ms-vehiculos
   python -m unittest discover -s test -v
   cd ..\ms-turnos
   python -m unittest discover -s test -v
   cd ..
   ```

   Cada ejecución debe terminar con `OK`.

3. Si se agrega o actualiza una librería, volver a fijar las versiones exactas en los `requirements.txt`
   (con el entorno virtual activado y las librerías instaladas):

   ```cmd
   python scripts\fijar_versiones.py
   ```

También se pueden ejecutar dentro de los contenedores, con el sistema levantado:

```cmd
docker compose exec ms-turnos python -m unittest discover -s test
```

## Endpoints disponibles

Todas las rutas empiezan con `http://localhost:8080/api/v1` (el API Gateway). Los cuerpos son JSON.
Las rutas protegidas requieren el encabezado `Authorization: Bearer <token>`, con el token que devuelve el login.

| Acceso  | Significado                                                       |
|---------|-------------------------------------------------------------------|
| Público | No requiere token                                                 |
| Token   | Cualquier usuario con token válido; sin token o vencido → 401     |
| Admin   | Solo rol admin; con token de cliente → 403                        |

### ms-usuarios

| Método | Ruta                | Acceso  | Descripción                               | Cuerpo / parámetros                   | Respuesta OK |
|--------|---------------------|---------|-------------------------------------------|---------------------------------------|--------------|
| POST   | `/usuarios`         | Público | Registrar cliente (HU-01)                 | `{"nombre", "email", "password"}`     | 201          |
| POST   | `/auth/login`       | Público | Iniciar sesión; devuelve el token (HU-02) | `{"email", "password"}`               | 200 `{"access_token"}` |
| GET    | `/usuarios/perfil`  | Token   | Datos del dueño del token (HU-03)         | —                                     | 200          |
| GET    | `/usuarios`         | Admin   | Listar todos los usuarios (HU-04)         | —                                     | 200          |

### ms-vehiculos

| Método | Ruta               | Acceso | Descripción                              | Cuerpo / parámetros                                  | Respuesta OK |
|--------|--------------------|--------|------------------------------------------|------------------------------------------------------|--------------|
| POST   | `/vehiculos`       | Token  | Registrar vehículo propio (HU-05)        | `{"patente", "tipo", "marca", "modelo", "anio"}`     | 201          |
| GET    | `/vehiculos`       | Token  | Listar mis vehículos activos (HU-06)     | —                                                    | 200          |
| PUT    | `/vehiculos/<id>`  | Token  | Modificar vehículo propio (HU-07)        | mismo cuerpo que el alta                             | 200          |
| DELETE | `/vehiculos/<id>`  | Token  | Baja lógica de vehículo propio (HU-08)   | —                                                    | 204          |

`tipo`: `moto`, `auto`, `camioneta` o `camion`. `patente`: 6 o 7 letras y números (ej. `AB123CD`).

### ms-turnos

| Método | Ruta                                   | Acceso | Descripción                                   | Cuerpo / parámetros                          | Respuesta OK |
|--------|----------------------------------------|--------|-----------------------------------------------|----------------------------------------------|--------------|
| GET    | `/turnos/disponibilidad?fecha=AAAA-MM-DD` | Token | Boxes libres de cada horario (HU-09)       | `fecha` en la URL                            | 200          |
| POST   | `/turnos`                              | Token  | Reservar turno común o de camión (HU-10, HU-11) | `{"vehiculo_id", "fecha": "AAAA-MM-DD", "hora": "HH:MM"}` | 201 |
| GET    | `/turnos`                              | Token  | Ver mis turnos (HU-12)                        | —                                            | 200          |
| DELETE | `/turnos/<id>`                         | Token  | Cancelar turno propio y futuro (HU-13)        | —                                            | 204          |
| GET    | `/turnos/agenda?fecha=AAAA-MM-DD`      | Admin  | Agenda del día (HU-14)                        | `fecha` en la URL                            | 200          |

Errores de la reserva: 400 (domingo, fecha pasada u horario inválido), 404 (el vehículo no es del cliente),
409 (sin boxes libres) y 503 (ms-vehiculos no responde o el Circuit Breaker está abierto).

### Health checks (públicos)

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/health` | El gateway responde |
| GET | `/health/usuarios`, `/health/vehiculos`, `/health/turnos` | 200 si el servicio responde y llega a su base; 503 si no |

## Documentación

| Archivo | Contenido |
|---------|-----------|
| [docs/requerimientos.md](docs/requerimientos.md) | Requerimientos funcionales, no funcionales y reglas de negocio |
| [docs/historias-de-usuario.md](docs/historias-de-usuario.md) | Historias de usuario, tareas técnicas y plan de sprints |
| [docs/patrones-microservicios.md](docs/patrones-microservicios.md) | Patrones de microservicios: problema que resuelve cada uno y dónde está |
| [docs/12-factores.md](docs/12-factores.md) | Cumplimiento de los 12 factores y cómo comprobarlo |
| [docs/principios.md](docs/principios.md) | Dónde se aplican TDD, DRY, KISS, SOLID y YAGNI |
| [docs/despliegue.puml](docs/despliegue.puml) | Diagrama de despliegue: gateway, servicios, migraciones y bases |
| `docs/clases_ms_*.puml` | Diagramas de clases de cada microservicio |
| [docs/secuencia_reserva_turno_comun.puml](docs/secuencia_reserva_turno_comun.puml) | Secuencia de la reserva de turno común entre microservicios |
| [docs/secuencia_reserva_turno_camion.puml](docs/secuencia_reserva_turno_camion.puml) | Secuencia de la reserva de turno de camión |

Los diagramas `.puml` se ven en VS Code con la extensión PlantUML (`Alt + D`).

## Trabajo futuro

- Recomendación de filtros (aire, aceite, combustible y habitáculo) según el vehículo.
