# Guía de la demo en vivo — TB2 (sustentación, semana 15)

Duración sugerida: **7 minutos**. La demo se hace desde el **frontend RutaSegura**; los comandos de la PC4 (más abajo) quedan como plan B.

## 0. Antes de exponer (10 minutos antes)
```powershell
docker compose up -d --build                 # 7 contenedores: web, api, nodo1-3, postgres, redis
docker compose ps                            # todos deben estar Up
python scripts/06_pruebas_funcionales.py funcional   # opcional: 41/41 en 20 s, sirve de "chequeo previo"
```
Abrir **http://localhost:3000** (frontend) y **http://localhost:8080/swagger** en otra pestaña.
Si un puerto está ocupado, cambiarlo en `.env` (`API_PORT`, `WEB_PORT`, `PG_PORT`, `REDIS_PORT`) y volver a ejecutar `docker compose up -d`.
El mapa usa teselas de OpenStreetMap (necesita internet); sin internet las zonas se dibujan igual sobre fondo gris.

## 1. Login y roles (45 s)
1. Entrar con `admin / clave-mala` → mensaje «Usuario o contraseña incorrectos» (401).
2. Entrar con `admin / admin123`. Señalar arriba a la derecha: **Administrador** y el indicador **«Sistema operativo · 3/3 nodos»**.
> Qué decir: el login devuelve un JWT firmado (HS256, 2 h) con el rol dentro; el frontend lo guarda en sessionStorage.

## 2. Impacto social: la respuesta a la pregunta (1 min)
Vista **Impacto social**. Leer la pregunta del recuadro azul y los indicadores:
- **56.4 %** de los fallecidos en 5 de 15 zonas; franja más crítica **18:00-20:59**; zona n.° 1 San Martín de Porres.
- Gráfico por hora (barras rojas = franja crítica) y barras por zona.
- Tabla de recomendaciones: franja crítica y **acción sugerida** por zona (patrullaje, ambulancia, control peatonal o de velocidad).
> Qué decir: son siniestros **reales** de PostgreSQL (`GET /api/resumen`), no la data aumentada.

## 3. Mapa de zonas (45 s)
Clic en **Ver mapa** de la zona 1 → el mapa vuela a Lima; panel con casos reales, franja pico 05:00 (atropellos) y gráfico horario.
Clic en la zona 2 (Virú) en la lista → pico al anochecer: **cada zona tiene su propia franja**.

## 4. Consultar riesgo (1 min)
Botón **Consultar riesgo aquí** (o vista Consultar riesgo):
- Lima a las 19:00 → **RIESGO ALTO**. Tocar la hora 03:00 en la tira de 24 horas → baja el riesgo.
- Elegir **Juliaca** en «Lugar rápido» → otra zona y otro nivel.
- Mostrar al pie: *cálculo en el servidor 0.1 ms · respuesta total < 100 ms*.

## 5. Registrar un siniestro (45 s)
Vista **Siniestros** → clic en el mini mapa (Lima), hora 19, 1 fallecido, LIMA → **Registrar**.
Aviso «asignado a la zona 1» y la fila nueva resaltada arriba; luego **Eliminar** → diálogo de confirmación.

## 6. Clúster en vivo y entrenamiento distribuido (1 min)
Vista **Clúster y modelo**: 6 servicios en verde, chip **en vivo** (WebSocket), latencias por endpoint (todas ✓ < 100 ms).
**Entrenar en el clúster** (k = 15) → ~17 iteraciones en ~25 ms sobre 3 nodos; aparece en el historial (PostgreSQL).
**Tolerancia a fallos (opcional):** `docker compose stop nodo3` → la tarjeta del nodo 3 se pone en rojo y la barra superior dice «Sistema degradado · 2/3 nodos»; entrenar → error 503. Luego `docker compose start nodo3`.

## 7. Seguridad (1 min)
1. **Salir** y entrar como `analista / analista123` → rol **Lector**: en Siniestros aparece el aviso 🔒 y no hay formulario.
2. Probar que la API lo impide de verdad (no solo la interfaz):
```powershell
$TL = (curl.exe -s -X POST http://localhost:8080/api/login -d '{\"usuario\":\"analista\",\"clave\":\"analista123\"}' | ConvertFrom-Json).token
curl.exe -s -X POST http://localhost:8080/api/siniestros -H "Authorization: Bearer $TL" -d '{\"lat\":-12,\"lon\":-77,\"hora\":1,\"fallecidos\":1,\"departamento\":\"LIMA\"}'   # → 403
curl.exe -s -o NUL -w "%{http_code}
" -X OPTIONS -H "Origin: http://evil.com" -H "Access-Control-Request-Method: POST" http://localhost:8080/api/siniestros   # → 403 (CORS)
1..7 | % { curl.exe -s -o NUL -w "%{http_code} " -X POST http://localhost:8080/api/login -d '{\"usuario\":\"admin\",\"clave\":\"x\"}' }   # → 401 ... 429
```
> Qué decir: roles (403), CORS con lista blanca, límite de 5 intentos de login por minuto (429 + Retry-After), 20 req/s por IP, cabeceras de seguridad y secretos en `.env`.

## 8. Cierre: evidencia experimental (30 s)
Mostrar `docs/evidencias_tb2/RESUMEN.md` o la diapositiva: **41/41** pruebas de API, **19/19** pruebas E2E, rate limit exacto (111 de 200) y la **validación temporal**: las 5 zonas de 2021-2023 explican el **63.3 %** de los fallecidos de 2024-2025.

## Si algo falla (TB2)
| Síntoma | Arreglo |
|---|---|
| El frontend no carga | `docker compose ps`: el servicio `web` debe estar Up; revisar `WEB_PORT` en `.env` |
| «API no disponible» arriba a la derecha | `docker compose logs api`; esperar a que diga «API lista» |
| «Demasiadas solicitudes» | Es el rate limit (prueba de seguridad). Esperar los segundos indicados o `docker compose restart api` |
| El mapa sale gris | Sin internet para las teselas de OpenStreetMap; las zonas y los datos funcionan igual |
| Sesión cerrada sola | El JWT expira a las 2 h; volver a entrar |

---

# Anexo: demo por comandos de la PC4 (plan B)

Orden pensado para ~5 min. Cada paso muestra **qué ejecutar**, **qué debe verse** y **qué cambia**.
Alternativa a curl: importar `docs/postman/PC4_API_Siniestros.postman_collection.json` en Postman y pulsar *Run collection* (cada request valida latencia < 100 ms).

## 0. Antes de exponer (hacerlo 10 min antes)
```powershell
docker compose up -d --build        # levanta 3 nodos ML + API + Postgres + Redis
docker compose ps                   # los 6 contenedores deben estar Up
```
Abrir en el navegador: **http://localhost:8080/swagger** (necesita internet para cargar Swagger UI).
Usuarios de prueba: `admin / admin123` (escribe), `analista / analista123`.

## 1. Clúster vivo — `GET /health`
```powershell
curl.exe -s http://localhost:8080/health
```
Debe verse: `"nodos_activos":3`, `"postgres":"ok"`, `"redis":"ok"`, y los 3 nodos con ~2 930 puntos cada uno (partición de 8 791 puntos reales) y `rtt_ms` de 2–4 ms.
**Demo de tolerancia:** `docker compose stop nodo3` → repetir: `nodos_activos":2`. Luego `docker compose start nodo3`.

## 2. Autenticación JWT — `POST /api/login`
```powershell
curl.exe -s -X POST http://localhost:8080/api/login -H "Content-Type: application/json" -d '{\"usuario\":\"admin\",\"clave\":\"admin123\"}'
```
Devuelve `{"token":"eyJ...","tipo":"Bearer","expira_en_s":7200,"rol":"admin"}`. Guardar el token:
```powershell
$T = (curl.exe -s -X POST http://localhost:8080/api/login -H "Content-Type: application/json" -d '{\"usuario\":\"admin\",\"clave\":\"admin123\"}' | ConvertFrom-Json).token
```
Con clave mala → **401** `{"error":"credenciales inválidas"}`.

## 3. Caché Redis — `GET /api/zonas`
```powershell
curl.exe -s -i http://localhost:8080/api/zonas | Select-String "X-Cache|X-Response-Time"
```
Primera vez: `X-Cache: MISS`; repetir: `X-Cache: HIT`. Dura 60 s. `GET /api/zonas/1` da el detalle de la zona más crítica (SAN MARTIN DE PORRES, LIMA, 19.86 % de fallecidos); `/api/zonas/99` → **404**.

## 4. La predicción (< 100 ms) — `POST /api/predict`
```powershell
curl.exe -s -i -X POST http://localhost:8080/api/predict -d '{\"lat\":-12.0464,\"lon\":-77.0428,\"hora\":18}'
```
Respuesta real obtenida: `zona_ranking:1`, `"SAN MARTIN DE PORRES, LIMA"`, `distancia_km:9.8`, `riesgo:0.865`, `nivel:"ALTO"`, `calculo_ms:0.17`. La cabecera `X-Response-Time` muestra ~0.2 ms (servidor).
**Cambios para mostrar que responde a la entrada:** cambiar `hora` a 3 (baja el riesgo), o la ubicación a Cusco (`-13.5319,-71.9675`), o coordenadas de España (`40.4,-3.7`) → **400** "coordenadas fuera del Perú".
Medición de latencia total (500 peticiones, incluye arranque de curl): `bash scripts/latencia.sh 500` → p50 ≈ 5.6 ms, p99 ≈ 27 ms → **CUMPLE < 100 ms**.

## 5. Base de datos: leer, crear, borrar — `/api/siniestros`
```powershell
curl.exe -s "http://localhost:8080/api/siniestros?departamento=LIMA&limit=3"            # total real LIMA
curl.exe -s -X POST http://localhost:8080/api/siniestros                                 # sin token → 401
curl.exe -s -X POST http://localhost:8080/api/siniestros -H "Authorization: Bearer $T" -d '{\"lat\":-12.07,\"lon\":-77.05,\"hora\":19,\"fallecidos\":1,\"departamento\":\"lima\"}'
```
El POST con token devuelve **201** `{"id":8792,"zona_ranking_asignada":1,...}`. Repetir el GET: `total` sube en 1 y el nuevo id aparece primero.
Borrar: `curl.exe -s -X DELETE http://localhost:8080/api/siniestros/8792 -H "Authorization: Bearer $T"` → `{"eliminado":"8792"}`; el total vuelve a bajar. Verificación directa en Postgres:
```powershell
docker compose exec postgres psql -U siniestros -c "SELECT count(*) FROM siniestros;" -c "SELECT id,k,iteraciones,duracion_ms FROM entrenamientos;" -c "SELECT count(*), round(avg(latencia_ms)::numeric,3) AS ms_prom FROM consultas;"
```

## 6. Lo distribuido: entrenar en los 3 nodos — `POST /api/entrenar`
```powershell
curl.exe -s -X POST http://localhost:8080/api/entrenar -H "Authorization: Bearer $T" -d '{\"k\":15,\"max_iter\":50}'
```
Debe verse `"nodos":3`, `iteraciones`, `convergio:true`, `duracion_ms` y los 15 centroides con sus puntos. Cada iteración: la API difunde los centroides por TCP, cada nodo responde su parcial (MAP) y la API suma (REDUCE). Con `{"k":5}` salen 5 centroides. Sin token → **401**. Historial: `GET /api/entrenamientos` (queda guardado en Postgres).
**Con un nodo caído** (`docker compose stop nodo2`) → **503** `nodo nodo2:9000 no disponible` (se explica que no se devuelven resultados parciales falsos).

## 7. Panel admin y tiempo real
```powershell
curl.exe -s http://localhost:8080/api/admin/metricas -H "Authorization: Bearer $T"
```
Muestra uptime, peticiones, goroutines, memoria, p50/p95 por ruta y estado de nodos. WebSocket (empuja cada 1 s): en Postman → *New → WebSocket* → `ws://localhost:8080/ws/metricas?token=<TOKEN>`.

## Si algo falla
| Síntoma | Causa / arreglo |
|---|---|
| `docker compose` no conecta | Abrir Docker Desktop y esperar a que diga *Running* |
| Swagger en blanco | Sin internet (carga Swagger UI desde unpkg); usar Postman |
| `/health` con nodo `activo:false` | `docker compose start nodoN` |
| Puerto 8080/5432/6379 ocupado | Cambiar `API_PORT`, `PG_PORT` o `REDIS_PORT` en `.env` |
| Reiniciar datos desde cero | `docker compose down -v && docker compose up -d --build` |

---

## Para tu compañera: acceder al clúster desde otra computadora

**Opción A (recomendada): levantar su propia copia.** Todo el entorno está en el repositorio, así que le basta con:
1. Instalar **Docker Desktop** y abrirlo hasta que diga *Running*.
2. `git clone <URL del repositorio>` y `git checkout develop` (o `main` cuando se haga el PR).
3. Dentro de la carpeta: `docker compose up -d --build` (la primera vez tarda unos minutos).
4. Listo: usa `http://localhost:3000` (frontend) y `http://localhost:8080` (API) en lugar de la IP de otra máquina. Postman, Swagger y Postgres funcionan igual que en esta guía.

**Opción B: usar el clúster que corre en tu computadora (misma red Wi-Fi).**
1. En tu PC: `ipconfig` y anota la dirección IPv4 (por ejemplo `192.168.1.25`).
2. Permitir los puertos en el firewall (PowerShell como administrador): `New-NetFirewallRule -DisplayName "RutaSegura" -Direction Inbound -Protocol TCP -LocalPort 3000,8080 -Action Allow`.
3. Ella abre `http://192.168.1.25:3000` (frontend; funciona sin tocar CORS porque nginx sirve todo desde el mismo origen) y usa `http://192.168.1.25:8080` en Postman y en `/swagger`. En la colección de Postman basta cambiar la variable `base`.
4. Para Postgres desde su equipo habría que abrir también el puerto 5432; es más simple que lo vea con la opción A.

**Capturas de Postgres.** Dos formas:
- Terminal: `docker compose exec postgres psql -U siniestros -c "SELECT count(*) FROM siniestros;" -c "SELECT id,k,iteraciones,duracion_ms FROM entrenamientos;" -c "SELECT * FROM zonas LIMIT 3;"`
- Interfaz gráfica (DBeaver o pgAdmin): servidor `localhost`, puerto `PG_PORT` de `.env` (5432 por defecto; solo escucha en 127.0.0.1), base `siniestros`, usuario `siniestros`, clave `POSTGRES_PASSWORD` de `.env`.

**Antes de las capturas, generar datos:** correr una vez `POST /api/entrenar` y 5–10 `POST /api/predict`, para que las tablas `entrenamientos` y `consultas` tengan filas. Capturas a tomar (en el informe, sección 3.10.3, están los marcadores en este orden): `docker compose ps`, Swagger, login con token, predict con el tiempo, Run collection, zonas con `X-Cache` MISS y HIT, entrenar con 3 nodos, `/health`, consultas en Postgres.
