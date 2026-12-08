# ParaBank API QA

Pruebas de API de transferencias y saldos sobre ParaBank en Docker.

## Levantar el entorno

```powershell
docker run -d --name parabank -p 8080:8080 parasoft/parabank
curl.exe -X POST http://localhost:8080/parabank/services/bank/initializeDB
```

Documentación de la API: http://localhost:8080/parabank/api-docs/index.html

## Ejecutar las pruebas

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -v
```

Las pruebas reinician los datos de ParaBank (`initializeDB`). Usar solo contra un entorno local o de pruebas.

## Cobertura

| Área | Casos |
|---|---|
| Transferencia válida | El saldo sale del origen y entra al destino |
| Montos inválidos | Cero, negativo, mayor que el saldo, no numérico |
| Cuentas inexistentes | Origen y destino |
| Consultas GET | Cuenta y cliente existentes; cuenta, cliente y transacción inexistentes |
| Actualización de clientes | Persistencia e idempotencia, campos obligatorios faltantes, cliente inexistente |
| Consistencia | Saldos, suma total y movimientos Debit/Credit (un centavo, decimales, saldo completo) |

Resultado actual: 22 passed, 18 xfailed.

## Defectos encontrados

| Issue | Defecto |
|---|---|
| [#1](https://github.com/juanmendoza-qa/parabank-api-qa/issues/1) | Un monto negativo invierte la dirección del dinero |
| [#2](https://github.com/juanmendoza-qa/parabank-api-qa/issues/2) | Acepta transferir más que el saldo disponible |
| [#3](https://github.com/juanmendoza-qa/parabank-api-qa/issues/3) | Acepta una transferencia de monto cero |
| [#5](https://github.com/juanmendoza-qa/parabank-api-qa/issues/5) | Actualizar sin un campo obligatorio devuelve 500 |
| [#6](https://github.com/juanmendoza-qa/parabank-api-qa/issues/6) | Actualizar un cliente inexistente responde 200 |

Están marcados como `xfail(strict=True)`: no rompen el pipeline, pero si se corrigen, la prueba avisa para quitar la marca.

Supuesto: las cuentas no permiten sobregiro. No se contó con una especificación de negocio que lo confirme.

## Pruebas de seguridad

`tests/test_seguridad.py` cubre una primera revisión según el OWASP API Security Top 10 (2023), solo contra ParaBank local.

| Issue | Hallazgo | Severidad |
|---|---|---|
| [#10](https://github.com/juanmendoza-qa/parabank-api-qa/issues/10) | Transferencias sin autenticación | Crítica |
| [#11](https://github.com/juanmendoza-qa/parabank-api-qa/issues/11) | Datos personales y SSN sin autenticación | Crítica |
| [#12](https://github.com/juanmendoza-qa/parabank-api-qa/issues/12) | Cuentas y saldos sin autenticación | Alta |
| [#13](https://github.com/juanmendoza-qa/parabank-api-qa/issues/13) | Login sin límite observable tras 10 intentos | Media |
| [#14](https://github.com/juanmendoza-qa/parabank-api-qa/issues/14) | Credenciales en la URL del login (sin prueba automatizada) | Media |
| [#16](https://github.com/juanmendoza-qa/parabank-api-qa/issues/16) | Un usuario autenticado puede leer datos de otro (BOLA) | Crítica |
| [#17](https://github.com/juanmendoza-qa/parabank-api-qa/issues/17) | Un usuario autenticado puede transferir desde una cuenta ajena (BOLA) | Crítica |
| [#18](https://github.com/juanmendoza-qa/parabank-api-qa/issues/18) | Una cabecera Authorization que no es Basic evita la autenticación | Crítica |

`tests/test_autorizacion.py` registra un segundo usuario y prueba la autorización entre usuarios autenticados sobre `services_proxy` (#16 a #18).

## Pruebas de interfaz (Playwright)

`tests/test_interfaz.py` automatiza la interfaz web de ParaBank con Playwright, solo contra ParaBank local.

| Prueba | Qué comprueba |
|---|---|
| Login válido | Aparece el resumen de cuentas y el enlace Log Out |
| Clave incorrecta | Muestra el error y no inicia sesión |
| Página protegida sin sesión | No se muestran cuentas |
| Cerrar sesión | Vuelve al panel de login |
| Transferencia | Transfiere 1 desde la interfaz y aparece "Transfer Complete!" |
| [#21](https://github.com/juanmendoza-qa/parabank-api-qa/issues/21) | Página protegida sin sesión muestra un error interno en vez de pedir login (xfail) |

Instalación y ejecución:

```powershell
pip install -r requirements-ui.txt
playwright install chromium
pytest tests/test_interfaz.py -v --headed --slowmo 500
```

Si Playwright no está instalado, estas pruebas se omiten y el pipeline no se rompe.

## Pruebas de interfaz con Cypress

En `cypress-ui/`, solo contra ParaBank local. Requiere Node 22 y Chrome.

| Prueba | Qué comprueba |
|---|---|
| Login | Credenciales válidas, clave incorrecta y cierre de sesión |
| Página protegida sin sesión | No se muestran cuentas |
| Transferencia | Crea cuentas por API, transfiere por la interfaz y verifica ambos saldos |
| Error del servicio | Simula un 500 con `cy.intercept`: muestra el error y no confirma |
| [#21](https://github.com/juanmendoza-qa/parabank-api-qa/issues/21) | Pide iniciar sesión (omitida con `it.skip` mientras siga el defecto) |

```powershell
cd cypress-ui
npm ci
npx cypress run --browser chrome
```

El flujo `.github/workflows/cypress.yml` las ejecuta en cada push a `feat/cypress`.

| | Playwright con pytest | Cypress |
|---|---|---|
| Lenguaje | Python | JavaScript |
| Obtener un valor | Directo: `valor = saldo(cuenta)` | Comandos en cola: se usa dentro de `.then()` |
| Reutilizar pasos | Funciones y fixtures | Comandos propios (`cy.iniciarSesion`) |
| Simular respuestas | `page.route` | `cy.intercept` |
| Defecto conocido | `xfail(strict=True)`: la ejecuta y avisa si se corrige | `it.skip`: no la ejecuta |

## Observaciones

- La especificación OpenAPI declara solo respuestas `default`, sin códigos de éxito ni de error.
- No hay endpoints PUT: el cliente se actualiza con POST y exige todos los campos.
- La respuesta de login incluye el `ssn` del cliente sin enmascarar.

## Las mismas pruebas en Postman y Newman

La colección [postman/ParaBank.postman_collection.json](postman/ParaBank.postman_collection.json) cubre transferencias y consultas con una segunda herramienta. Con ParaBank levantado:

```powershell
npx newman run postman/ParaBank.postman_collection.json
```

La primera petición reinicia los datos: usar solo contra un entorno local o de pruebas.

| | pytest | Postman y Newman |
|---|---|---|
| Alcance | Transferencias, consultas, actualización de clientes y consistencia | Transferencias (7 casos) y consultas (5 casos) |
| Preparación de datos | Fixtures | Pre-request scripts |
| Defectos conocidos | `xfail(strict=True)`: no rompen la ejecución | Aparecen como fallas |
| Pipeline | Sí | No, ejecución manual |

Resultado de Newman contra ParaBank local (2026-12-05): 29 verificaciones, 22 correctas y 7 fallidas. Las fallas corresponden a los defectos [#1](https://github.com/juanmendoza-qa/parabank-api-qa/issues/1), [#2](https://github.com/juanmendoza-qa/parabank-api-qa/issues/2) y [#3](https://github.com/juanmendoza-qa/parabank-api-qa/issues/3).

## Pipeline

GitHub Actions levanta ParaBank en Docker, espera a que la API responda, ejecuta las pruebas y sube el reporte JUnit. Corre en cada pull request y en cada push a `main`.

## Prueba de carga

Script de k6 con umbrales de errores, p95, checks y saldo conservado.

```powershell
docker run --rm -v "${PWD}:/work" -w /work grafana/k6 run carga/transferencias.js
```

Resultados, conclusiones y límites en [carga/REPORTE.md](carga/REPORTE.md). La prueba de carga se ejecuta manualmente; no forma parte del pipeline.
