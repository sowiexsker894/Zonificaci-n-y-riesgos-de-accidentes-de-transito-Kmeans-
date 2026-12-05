# Zonificación y riesgo de accidentes de tránsito — K-Means distribuido en Go

Curso 1ACC0065 Programación Concurrente y Distribuida (UPC). Identifica las zonas y horas con más siniestros de tránsito
fatales en el Perú (ONSV-MTC 2021-2025) para priorizar el patrullaje preventivo y la ubicación de ambulancias.

**Pregunta de impacto social:** ¿en qué zonas y horas se concentran los siniestros de tránsito fatales en el Perú?
**Respuesta (datos reales):** 5 de 15 zonas concentran el 56.7 % de los fallecidos y la franja más crítica es 18:00-20:59.
Las 5 zonas críticas de 2021-2023 explican el 63.3 % de los fallecidos de 2024-2025.

## Arquitectura

```
Navegador ──► web (nginx :3000, SPA RutaSegura) ──► api (Go :8080: CORS, rate limit, JWT + roles, REST, WebSocket)
                                                        ├── nodo1, nodo2, nodo3 (Go :9000, MAP de K-Means por TCP)
                                                        ├── PostgreSQL (zonas, siniestros, entrenamientos)
                                                        └── Redis (caché de zonas)
```

## Cómo ejecutarlo

Requisitos: Docker Desktop.

```bash
cp .env.example .env          # cambie JWT_SECRET (python -c "import secrets;print(secrets.token_hex(32))")
docker compose up -d --build  # 7 contenedores: web, api, 3 nodos, postgres, redis
```

| Qué | Dirección |
|---|---|
| Frontend web RutaSegura | http://localhost:3000 |
| Swagger (documentación de la API) | http://localhost:8080/swagger |
| Estado del clúster | http://localhost:8080/health |

Usuarios de prueba: `admin / admin123` (registra siniestros y entrena) y `analista / analista123` (solo lectura).
Si un puerto está ocupado, cámbielo en `.env` (`API_PORT`, `WEB_PORT`, `PG_PORT`, `REDIS_PORT`).

## Políticas de seguridad de la API

Autorización por rol (lector → 403), JWT HS256 de 2 h, CORS con lista blanca (`ALLOWED_ORIGINS`), verificación de origen
en el WebSocket, limitación de tasa por IP (20 req/s, ráfaga 60; login 5/min → 429), cuerpo máximo de 64 KB, cabeceras de
seguridad, secretos en `.env` y PostgreSQL/Redis solo en 127.0.0.1. Detalle en `internal/api/seguridad.go`.

## Pruebas y evaluación experimental

```bash
go test ./...                                          # unitarias (limpieza, K-Means, JWT, seguridad)
python scripts/06_pruebas_funcionales.py funcional     # 41 casos contra el sistema en ejecución
python scripts/06_pruebas_funcionales.py limite        # experimento de rate limiting
python scripts/07_impacto_social.py                    # impacto social y validación temporal
cd tests/e2e && npm install && node e2e.js             # 19 casos E2E del frontend (Chrome headless)
```

Resultados en `docs/evidencias_tb2/` (resumen en `docs/evidencias_tb2/RESUMEN.md`).

## Estructura

| Carpeta | Contenido |
|---|---|
| `cmd/` | Ejecutables: `loader` (limpieza), `kmeans`, `nodo` (nodo ML), `api` (coordinador) |
| `internal/` | `limpieza`, `cargador`, `kmeans`, `red` (TCP), `api` (REST, seguridad, Postgres, Redis) |
| `web/` | Frontend RutaSegura (`public/`) y configuración de nginx |
| `scripts/` | Preparación de datos (01-03), gráficos (04), informes (05, 08) y evaluación (06, 07) |
| `tests/e2e/` | Prueba de extremo a extremo del frontend |
| `docs/` | Informes PC3, PC4 y TB2, bitácora, guía de demostración, evidencias y gráficos |

Informe final: `docs/1ACC0065_TB2_202610_Informe_U20221a963.docx` · Guía de la demo: `docs/GUIA_DEMO.md` · Bitácora: `docs/BITACORA.md`.
