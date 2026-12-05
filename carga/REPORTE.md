# Reporte de carga: transferencias en ParaBank

Fecha: 2026-12-05. Herramienta: k6 v2.4.0 en Docker. Entorno: ParaBank en Docker, en el mismo PC.

## Carga aplicada

- 60 segundos: subida a 10 usuarios virtuales (10 s), carga sostenida (40 s) y bajada (10 s).
- Cada iteración: una transferencia de 0.01 entre dos cuentas, una consulta del origen y 1 s de pausa.
- Total: 500 iteraciones y 1006 peticiones HTTP, incluida la preparación y la verificación final (16.7 peticiones por segundo en promedio).

## Resultados

| Medida | Umbral | Resultado |
|---|---|---|
| Errores HTTP | menor que 1% | 0.00% (0 de 1006) |
| Duración p95 | menor que 500 ms | 13.61 ms |
| Checks | mayor que 99% | 100% (1000 de 1000) |
| Saldo conservado | 100% | Cumplido |

Duración media: 8.56 ms. Máxima: 92.04 ms.

Saldos finales: origen 95.00, destino 105.00, suma 200.00. Coincide con 500 transferencias de 0.01 partiendo de 100.00 en cada cuenta.

## Conclusiones

Con esta carga, ParaBank cumplió los cuatro umbrales y no se perdió ni se duplicó ninguna transferencia.

## Límites de la prueba

- Los umbrales son supuestos propios; no hay un requisito de rendimiento definido.
- La carga es baja y corta. No permite saber cuál es la capacidad máxima ni cómo se comporta en periodos largos.
- k6 y ParaBank corrieron en el mismo equipo, sin red real entre ellos. Los tiempos no representan un entorno productivo.
- Todas las transferencias usaron el mismo par de cuentas y en la misma dirección.
- Es una sola ejecución.

## Cómo repetirla

```powershell
docker run --rm -v "${PWD}:/work" -w /work grafana/k6 run carga/transferencias.js
```

La prueba reinicia los datos de ParaBank. Usar solo contra un entorno local.
