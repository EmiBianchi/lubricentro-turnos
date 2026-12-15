# Patrones de microservicios aplicados

Referencia: catálogo de patrones de microservicios de Chris Richardson (microservices.io).
Como indican los apuntes de la cátedra, *para aplicar un patrón tiene que aparecer un problema*:
cada patrón de esta lista se eligió porque resuelve un problema concreto del sistema.

Diagrama general: [despliegue.puml](despliegue.puml).

## Resumen

| Patrón | Problema que resuelve | Dónde está |
|---|---|---|
| [API Gateway](#api-gateway) | El cliente tenía que conocer 3 puertos y 3 direcciones | `docker/nginx/nginx.conf`, servicio `api-gateway` |
| [Circuit Breaker](#circuit-breaker) | Con ms-vehiculos caído, cada reserva esperaba 5 s para fallar | `ms-turnos/app/services/circuit_breaker.py` |
| [Health Check API](#health-check-api) | Docker no sabía si un servicio estaba listo, solo si su contenedor existía | `app/resources/salud_resource.py` (los 3) |
| [Database per Service](#database-per-service) | Un servicio no debe depender de las tablas de otro | `docker/postgres/init/01-crear-bases.sql` |
| [Access Token (JWT)](#access-token-jwt) | Validar al usuario sin llamar a ms-usuarios en cada pedido | `ms-usuarios/app/services/auth_service.py` |
| [Remote Procedure Invocation (REST)](#remote-procedure-invocation-rest) | ms-turnos necesita datos de ms-vehiculos | `ms-turnos/app/services/cliente_vehiculos.py` |
| [Externalized Configuration](#externalized-configuration) | Las direcciones y claves cambian entre computadora y Docker | `app/config/config.py` (los 3) |
| [Service Instance per Container](#service-instance-per-container) | Cada servicio se construye y despliega por separado | `ms-*/Dockerfile` |
| [Log Aggregation](#log-aggregation) | Ver en un solo lugar qué pasó en los 3 servicios | `app/config/logs.py` (los 3) |
| [Service Discovery por la plataforma](#service-discovery-por-la-plataforma) | Encontrar a otro servicio sin escribir su IP | red `lubricentro_red` de Docker |

---

## API Gateway

**Problema.** Sin gateway, el cliente tenía que saber que los usuarios están en el puerto 5001, los
vehículos en el 5002 y los turnos en el 5003. Si mañana se separa o se escala un servicio, todos los
clientes tendrían que cambiar.

**Solución.** Un contenedor nginx es el **único punto de entrada** (`http://localhost:8080`). Mira la
ruta del pedido y lo deriva al microservicio que corresponde:

| Ruta | Servicio |
|---|---|
| `/api/v1/usuarios`, `/api/v1/auth` | ms-usuarios |
| `/api/v1/vehiculos` | ms-vehiculos |
| `/api/v1/turnos` | ms-turnos |
| `/api/v1/health/<servicio>` | health check de ese servicio |

Los microservicios ya **no publican puertos** hacia la computadora: solo se llega a ellos a través
del gateway. Además, el gateway agrega un `X-Request-ID` a cada pedido, que aparece en los logs del
servicio (ver Log Aggregation).

**Ejemplo simple.** Es como la recepción de un edificio: el visitante no necesita saber en qué
oficina trabaja cada persona; dice a quién busca y la recepción lo deriva.

## Circuit Breaker

**Problema.** Para reservar, ms-turnos le consulta el vehículo a ms-vehiculos. Si ms-vehiculos se
cae, cada reserva esperaba el timeout de 5 segundos antes de responder 503. Con muchos clientes,
los procesos de ms-turnos quedaban ocupados esperando a un servicio que ya se sabía caído.

**Solución.** `CircuitBreaker` envuelve la llamada a ms-vehiculos y tiene tres estados:

| Estado | Qué hace | Cuándo cambia |
|---|---|---|
| Cerrado | Deja pasar las llamadas y cuenta las fallas seguidas | Tras `VEHICULOS_FALLAS_PARA_ABRIR` fallas seguidas (3) → abierto |
| Abierto | Responde 503 **al instante**, sin llamar a ms-vehiculos | Pasados `VEHICULOS_SEGUNDOS_ABIERTO` (30 s) → semiabierto |
| Semiabierto | Deja pasar una llamada de prueba | Si sale bien → cerrado; si falla → abierto otra vez |

`ClienteVehiculosProtegido` agrega el circuito al cliente HTTP **sin modificarlo** (patrón Decorator)
y `TurnoService` no cambió: sigue recibiendo un `ClienteVehiculos`.

**Ejemplo simple.** Es la llave térmica de una casa: si hay un problema, corta enseguida en vez de
seguir intentando; después se prueba subirla de nuevo.

**Tests:** `ms-turnos/test/test_circuit_breaker.py` (los tres estados, con un reloj falso para no
esperar 30 s) y `test_reservar_turno.py` (tras 3 fallas, la cuarta reserva ya no consulta a ms-vehiculos).

## Health Check API

**Problema.** Con `depends_on: service_started`, Docker arrancaba ms-turnos apenas existía el
contenedor de ms-vehiculos, aunque todavía no pudiera atender pedidos.

**Solución.** Cada servicio expone `GET /api/v1/health` (público): responde 200 si el proceso
funciona y llega a su base de datos, y 503 si no. Docker lo consulta cada 15 s (`healthcheck` en
`docker-compose.yml`) y los servicios que dependen de otro esperan a que esté `healthy`.
No consulta a otros microservicios: si lo hiciera, la caída de uno marcaría como enfermos a todos.

## Database per Service

Cada microservicio tiene su propia base (`usuarios_db`, `vehiculos_db`, `turnos_db`) y solo accede
a la suya. Cuando ms-turnos necesita un dato de un vehículo, se lo pide a ms-vehiculos por HTTP;
nunca lee la tabla `vehiculos`. Por eso el turno guarda una copia de la patente y el tipo.

## Access Token (JWT)

ms-usuarios emite un token JWT firmado al iniciar sesión, con el id y el rol del usuario.
ms-vehiculos y ms-turnos verifican la firma con la misma `JWT_SECRET_KEY` y saben quién es el
usuario **sin consultar a ms-usuarios** en cada pedido.

## Remote Procedure Invocation (REST)

Los servicios se comunican por HTTP con JSON (RNF-09). ms-turnos reenvía el token del cliente a
`GET /api/v1/vehiculos` de ms-vehiculos, que solo devuelve los vehículos de ese cliente: así la
regla "el vehículo es del cliente" se valida donde viven esos datos.

## Externalized Configuration

Direcciones, claves y contraseñas se leen de variables de entorno (`DATABASE_URL`,
`JWT_SECRET_KEY`, `VEHICULOS_URL`, ...). El mismo código corre en la computadora y en Docker; solo
cambian los valores. Si falta una variable obligatoria el servicio no arranca y dice cuál falta.

## Service Instance per Container

Cada microservicio tiene su `Dockerfile` y corre en su propio contenedor. Se construye, se despliega
y se escala por separado: `docker compose up -d --scale ms-vehiculos=2`.

## Log Aggregation

Los tres servicios escriben sus logs en la salida estándar con el mismo formato:

```
2026-12-15 10:31:02,145 INFO [ms-turnos] pedidos: POST /api/v1/turnos 201 38 ms id=4f9c...
```

Docker junta las salidas y `docker compose logs -f` las muestra en un solo lugar y en orden. El
`id=` es el `X-Request-ID` del gateway: sirve para seguir un mismo pedido en varios servicios.

## Service Discovery por la plataforma

Ningún servicio tiene escrita la IP de otro. Usan el **nombre del servicio** (`ms-vehiculos`,
`postgresql_servidor`) y el DNS interno de Docker en la red `lubricentro_red` lo traduce a la
dirección del contenedor. Si un servicio se escala, el DNS devuelve todas sus instancias.

---

## Patrones de diseño (dentro de cada microservicio)

Además de los patrones de arquitectura de microservicios, el código usa los patrones de la materia:

| Patrón | Dónde |
|---|---|
| Factory | `create_app` (fábrica de la aplicación), `services/fabrica.py`, `FabricaReglas` |
| Repository | `repository/` de cada microservicio |
| Service Layer + Domain Model | `services/` y `models/` |
| Decorator | `@rol_requerido`, `ClienteVehiculosProtegido` |
| MVC | `models` (modelo), `mapping` (vista JSON), `resources` (controlador) |
| DTO | schemas de Marshmallow en `mapping/` |
