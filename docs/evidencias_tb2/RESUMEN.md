# Evaluación experimental — resumen (TB2)

Reproducir: `docker compose up -d --build`, luego `python scripts/06_pruebas_funcionales.py funcional|limite|carga`, `python scripts/07_impacto_social.py` y `cd tests/e2e && npm install && node e2e.js`.

## 1. Datos de prueba

| Conjunto | Origen | Tamaño | Uso |
|---|---|---:|---|
| Siniestros reales | ONSV-MTC 2021-2025 (`data/siniestros_base.csv`) | 9 105 | Impacto social y validación temporal |
| Siniestros reales en PostgreSQL | `data/kmeans_puntos_reales.csv` (con zona) | 8 791 | API, frontend, `/api/resumen` |
| Partición de entrenamiento / prueba | 2021-2023 / 2024-2025 | 6 872 / 2 233 siniestros | Validación temporal de zonas y franjas |
| Puntos de consulta fijos | 17 ciudades y tramos (Lima, Cusco, Juliaca, …) | 17 | Casos CP-11 a CP-14 y la UI |
| Puntos aleatorios en el Perú | semilla 1, lat −18 a −4, lon −80.5 a −69.5, hora 0-23 | 3 000 | Prueba de carga |
| Entradas inválidas | coordenadas de Madrid, hora 25, fallecidos 999, id `abc`, cuerpo de 70 KB, tokens falsos o vencidos | 12 | Validación y seguridad |
| Usuarios | `admin` (rol admin), `analista` (rol lector) | 2 | Autorización por rol |

## 2. Pruebas funcionales de la API: ver `pruebas_funcionales.md` (41/41 pasan)

## 3. Pruebas E2E del frontend: 19/19 pasan

| Caso | Estado |
|---|---|
| Login con contraseña incorrecta muestra error | PASA |
| Login admin entra a la app con rol Administrador | PASA |
| Impacto social muestra KPIs reales | PASA |
| Tabla de recomendaciones tiene 15 zonas | PASA |
| Mapa dibuja 15 zonas | PASA |
| Detalle de la zona 1 se carga | PASA |
| Consulta de riesgo en Lima a las 19:00 devuelve un nivel | PASA |
| Tira de 24 horas generada | PASA |
| Consulta por ciudad rápida (Juliaca) responde | PASA |
| Coordenadas fuera del Perú → mensaje de error | PASA |
| Validación del formulario de registro (campos vacíos) | PASA |
| Registrar siniestro desde la UI (admin) | PASA |
| Eliminar siniestro con confirmación | PASA |
| Clúster: 6 servicios activos (API, Postgres, Redis, 3 nodos) | PASA |
| WebSocket de métricas en vivo conectado | PASA |
| Entrenamiento distribuido desde la UI | PASA |
| Lector: formulario de registro oculto y aviso visible | PASA |
| API rechaza escritura de un lector (403) | PASA |
| Sin errores de JavaScript ni violaciones de CSP en consola | PASA |

## 4. Experimento E1 — efectividad del rate limiting (20 req/s, ráfaga 60)

Un cliente envió 200 peticiones en 2.62 s (76.4 req/s): **111 aceptadas** y **89 rechazadas con 429**. El valor teórico del token bucket es 60 + 20 × 2.62 ≈ 112 aceptadas, así que el límite se cumple.

## 5. Experimento E2 — latencia de `/api/predict` bajo concurrencia

Medido desde el cliente (incluye Python, la red de Docker Desktop en Windows y la serialización). El cálculo en el servidor es de ~0.1 ms (`calculo_ms`). La API se levantó con el límite de tasa desactivado para aislar el rendimiento.

| Clientes | Peticiones | Throughput (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | % < 100 ms |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 3000 | 82.5 | 7.81 | 28.53 | 30.82 | 100.0 |
| 10 | 3000 | 677.0 | 13.61 | 20.02 | 29.27 | 99.67 |
| 50 | 3000 | 643.5 | 66.31 | 109.89 | 130.33 | 90.33 |

## 6. Impacto social: ver `impacto_social.md`

