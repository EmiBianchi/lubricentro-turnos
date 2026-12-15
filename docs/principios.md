# Principios de diseño aplicados

Este documento reúne dónde y por qué se aplica cada principio. Antes esta información
estaba como etiquetas en los comentarios del código (`(DRY)`, `(SRP)`, etc.); se movió
aquí para que el código quede limpio y los comentarios expliquen solo decisiones técnicas.

## TDD (Test Driven Development)

Cada historia de usuario se desarrolló en el ciclo **rojo → verde → refactorizar**:

1. Primero un commit `test: ... (rojo)` con los tests de los criterios de aceptación (fallan).
2. Después un commit `feat: ...` con el código mínimo que los hace pasar.
3. Por último se refactoriza con todos los tests en verde.

Se ve en el historial de Git (por ejemplo `test: tests de agenda del dia para el admin (rojo) #14`
seguido de `feat: agenda del dia exclusiva del admin #14`).

| Tipo de test | Dónde | Ejemplo |
|---|---|---|
| Unitario (sin base de datos) | `test_*_service.py` | `TurnoService` con repositorios en memoria y reloj fijo |
| Integración (API + base SQLite) | `test_reservar_turno.py`, `test_registro.py`, ... | Endpoint de reserva contra la base |
| Comunicación entre servicios | `test_cliente_vehiculos.py` | Respuestas simuladas de ms-vehiculos |
| Sistema (los 3 servicios en Docker) | `scripts/verificar_integracion.py` | Registro → login → vehículo → turno |

## DRY (Don't Repeat Yourself)

| Dónde | Qué se evita repetir |
|---|---|
| `models/audit_mixin.py` y `models/soft_delete_mixin.py` | Las columnas de auditoría y `deleted_at` se heredan en lugar de escribirse en cada modelo. |
| `repository/base.py` | Buscar, listar, guardar y dar de baja se escriben una vez y los repositorios los heredan. |
| `ms-turnos/app/services/grilla_horaria.py` | Días, franjas, duración y boxes se definen en un solo lugar. |
| `ms-vehiculos/app/mapping/vehiculo_schema.py` | Alta y modificación usan el mismo schema y las mismas validaciones. |
| `ms-usuarios/app/services/usuario_service.py` (`_crear`) | Alta de cliente y de admin comparten el mismo método. |
| `ms-usuarios/app/resources/autorizacion.py` | El decorador `@rol_requerido` evita repetir `if rol != ...` en cada endpoint. |
| `ms-turnos/app/mapping/formatos.py` | Un solo formato de hora para recibir y devolver horarios. |
| `test/caso_base.py` | Preparación y ayudas comunes a todos los tests de un microservicio. |

## KISS (Keep It Simple, Stupid)

| Dónde | Decisión simple |
|---|---|
| `docker/postgres/` | Un único servidor PostgreSQL con una base por microservicio, en vez de tres servidores. |
| `ms-turnos/app/services/reloj.py` | Desfase fijo de -3 h para Argentina en lugar de depender del paquete `tzdata`. |
| `ms-turnos/app/services/cliente_vehiculos.py` | Se reutiliza el listado de vehículos del cliente en lugar de crear un endpoint nuevo en ms-vehiculos. |
| `manejo_errores.py` | Un diccionario excepción → código HTTP en lugar de condicionales encadenados. |

## SOLID

| Principio | Dónde | Cómo se cumple |
|---|---|---|
| **S** – Responsabilidad única | `models/usuario.py`, `services/security.py`, `services/auth_service.py` | El modelo solo guarda datos; el cifrado está en `security.py` y la emisión de tokens en `AuthService`, separada de `UsuarioService`. |
| **O** – Abierto/cerrado | `ms-turnos/app/services/reglas_reserva.py`, `manejo_errores.py`, `models/rol.py` | Un tipo de vehículo nuevo es otra subclase de `ReglaReserva`; un error nuevo es otra entrada del diccionario; un rol nuevo es otra fila. No se modifica el código existente. |
| **L** – Sustitución de Liskov | `ReglaTurnoComun` / `ReglaTurnoCamion`, `EncriptadorWerkzeug`, `ClienteVehiculosHTTP` | Quien usa la abstracción funciona igual con cualquier subclase, sin preguntar cuál es. |
| **I** – Segregación de interfaces | `repository/base.py` | Lectura, escritura y baja lógica son clases separadas: `OcupacionRepository` solo hereda la lectura. |
| **D** – Inversión de dependencias | `services/fabrica.py`, `TurnoService`, `UsuarioService`, `VehiculoService` | Los servicios reciben repositorios, reloj y cliente HTTP por constructor; la fábrica elige las implementaciones reales y los tests inyectan dobles en memoria. |

## YAGNI (You Aren't Gonna Need It)

- No se agregó frontend: la materia lo indica como opcional.
- ms-vehiculos no tiene un endpoint "buscar vehículo por id para otro servicio": ms-turnos usa el listado existente.
- La recomendación de filtros quedó como trabajo futuro en el README.
