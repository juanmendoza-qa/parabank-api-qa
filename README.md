# ParaBank API QA

Pruebas de API de transferencias y saldos sobre ParaBank en Docker.

## Dónde está cada herramienta

Cada herramienta tiene su propia rama, para ubicar rápido su código.

| Herramienta | Qué hay | Rama | Carpeta |
|---|---|---|---|
| pytest y requests | Transferencias, consultas, clientes y consistencia | `main` | `tests/` |
| Playwright | Interfaz web | [feat/playwright](https://github.com/juanmendoza-qa/parabank-api-qa/tree/feat/playwright) | `tests/test_interfaz.py` |
| Cypress | Interfaz web con una segunda herramienta y pipeline propio | [feat/cypress](https://github.com/juanmendoza-qa/parabank-api-qa/tree/feat/cypress) | `cypress-ui/` (solo en esa rama) |
| Postman y Newman | Colección de transferencias y consultas | [test/postman](https://github.com/juanmendoza-qa/parabank-api-qa/tree/test/postman) | `postman/` |
| k6 | Prueba de carga y reporte | `main` | `carga/` |
| OWASP API Top 10 | Revisión de seguridad | [test/seguridad-api](https://github.com/juanmendoza-qa/parabank-api-qa/tree/test/seguridad-api) | `tests/test_seguridad.py` |
| Autorización (BOLA) | Acceso entre usuarios | [test/autorizacion-bola](https://github.com/juanmendoza-qa/parabank-api-qa/tree/test/autorizacion-bola) | `tests/test_autorizacion.py` |
| Evals de IA | Evaluación de un asistente bancario ficticio | [feat/evals-ia](https://github.com/juanmendoza-qa/parabank-api-qa/tree/feat/evals-ia) | `evals_ia/` |

Salvo Cypress, todo está también en `main`. Las ramas se conservan como referencia; la versión más reciente es la de `main`.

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

Resultado de `pytest tests` sin Playwright (2026-12-27): 24 passed, 1 skipped, 20 xfailed.

## Pruebas metamórficas

Una prueba metamórfica no compara contra un valor esperado fijo: cambia la entrada y comprueba que el resultado cumpla una relación conocida. `tests/test_metamorficas.py` cubre tres:

| Relación | Qué se comprueba |
|---|---|
| Dividir | Transferir un monto de una vez o en partes mueve lo mismo |
| Ordenar | El orden de varias transferencias no cambia el resultado |
| Ida y vuelta | Enviar un monto y devolverlo deja los saldos iniciales |

Límite: un error que afecte por igual a las dos formas no se detecta. Por eso complementan a las pruebas con valor esperado, no las reemplazan.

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

## Pruebas de interfaz por herramienta

| Herramienta | Rama |
|---|---|
| Playwright | [feat/playwright](https://github.com/juanmendoza-qa/parabank-api-qa/tree/feat/playwright) |
| Cypress | [feat/cypress](https://github.com/juanmendoza-qa/parabank-api-qa/tree/feat/cypress) |

La rama de Cypress tiene 7 pruebas: 6 activas y 1 omitida por el defecto [#21](https://github.com/juanmendoza-qa/parabank-api-qa/issues/21). No está fusionada con `main` a propósito y tiene su propio pipeline.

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

## Evals de un asistente de IA

`evals_ia/` evalúa un asistente bancario **ficticio** (BancoDemo): inyección de prompts, fuga de datos, alucinaciones y acciones prohibidas. No necesita ParaBank.

- 35 casos, repetidos 20 veces en las corridas principales con `llama3.2:3b` en local.
- El prompt v2 subió los aciertos de 54,4 % a 65,9 %. El mínimo exigido es 95 %, así que **el asistente no aprueba**.
- También se puso a prueba a los calificadores: una revisión manual encontró 15 aprobados falsos, y se corrigieron las reglas.
- El workflow manual `Evals de IA` termina en rojo cuando el asistente no alcanza los umbrales. Es el resultado esperado, no un pipeline roto.

Método, límites y recomendaciones en el [informe final](evals_ia/INFORME.md). Proyecto desarrollado con apoyo de un asistente de IA. Antes de automatizar hubo una ronda manual: [reporte exploratorio](pruebas-ia/reporte-bancodemo.md).

## Pipeline

GitHub Actions levanta ParaBank en Docker, espera a que la API responda, ejecuta las pruebas y sube el reporte JUnit. Corre en cada pull request y en cada push a `main`.

## Prueba de carga

Script de k6 con umbrales de errores, p95, checks y saldo conservado.

```powershell
docker run --rm -v "${PWD}:/work" -w /work grafana/k6 run carga/transferencias.js
```

Resultados, conclusiones y límites en [carga/REPORTE.md](carga/REPORTE.md). La prueba de carga se ejecuta manualmente; no forma parte del pipeline.
