# Pruebas funcionales y de seguridad

Ejecutadas el 2026-12-04 20:45 contra `http://localhost:8081` · **41/41 casos pasan**.

| ID | Módulo | Caso | Esperado | Obtenido | Estado | ms |
|---|---|---|---|---|---|---:|
| CP-01 | Sistema | Estado del clúster | 200 y 3/3 nodos activos | 200, nodos 3/3, pg ok, redis ok | PASA | 26.62 |
| CP-02 | Autenticación | Login de administrador | 200, JWT con rol admin | 200, rol admin, expira 7200 s | PASA | 8.05 |
| CP-03 | Autenticación | Login de lector | 200, JWT con rol lector | 200, rol lector | PASA | 22.12 |
| CP-04 | Autenticación | Contraseña incorrecta | 401 | 401, credenciales inválidas | PASA | 16.37 |
| CP-05 | Autenticación | Login sin datos | 400 | 400, se requieren usuario y clave | PASA | 5.51 |
| CP-06 | Zonas | Listar zonas de riesgo | 200 y 15 zonas | 200, 15 zonas, X-Cache HIT | PASA | 15.48 |
| CP-07 | Zonas | Caché Redis en la segunda consulta | X-Cache: HIT | X-Cache HIT | PASA | 30.55 |
| CP-08 | Zonas | Detalle de la zona más crítica | San Martín de Porres | 200, SAN MARTIN DE PORRES (19.86 %) | PASA | 15.34 |
| CP-09 | Zonas | Zona inexistente | 404 | 404 | PASA | 28.87 |
| CP-10 | Impacto social | Resumen de zonas y horas críticas | franja 18:00-20:59, top 5 > 50 % | 200, franja 18:00-20:59, top 5 = 56.4 % | PASA | 30.24 |
| CP-11 | Predicción | Riesgo en Lima a las 19:00 | zona 1, nivel ALTO | 200, zona 1, ALTO (0.959) | PASA | 17.18 |
| CP-12 | Predicción | La hora cambia el riesgo | riesgo menor que a las 19:00 | 200, riesgo 0.772 < 0.959 | PASA | 13.81 |
| CP-13 | Predicción | Punto en Cusco | zona Anta (Cusco) | 200, ANTA, CUSCO, MEDIO | PASA | 15.62 |
| CP-14 | Predicción | Punto en Juliaca | zona Juliaca (Puno) | 200, JULIACA, PUNO, MEDIO | PASA | 15.37 |
| CP-15 | Predicción | Coordenadas fuera del Perú | 400 | 400, coordenadas fuera del Perú | PASA | 15.68 |
| CP-16 | Predicción | Hora inválida | 400 | 400, hora debe estar entre 0 y 23 | PASA | 4.52 |
| CP-17 | Predicción | Falta la latitud | 400 | 400 | PASA | 26.6 |
| CP-18 | Siniestros | Consultar siniestros de Lima | 200 y 3 registros | 200, 3 de 1837 | PASA | 21.15 |
| CP-19 | Seguridad | Registrar sin token | 401 | 401 | PASA | 5.3 |
| CP-20 | Seguridad | Lector intenta registrar | 403 | 403, su rol (lector) no tiene permiso para esta operación | PASA | 5.64 |
| CP-21 | Siniestros | Administrador registra un siniestro | 201 y zona 1 asignada | 201, id 8798, zona 1 | PASA | 18.25 |
| CP-22 | Siniestros | El registro aparece en la consulta | total +1 | 1837 → 1838, primer id 8798 | PASA | 7.04 |
| CP-23 | Validación | Registrar fuera del Perú | 400 | 400, coordenadas fuera del Perú | PASA | 18.66 |
| CP-24 | Validación | Fallecidos imposibles | 400 | 400, fallecidos debe estar entre 1 y 50 | PASA | 5.33 |
| CP-25 | Seguridad | Lector intenta eliminar | 403 | 403 | PASA | 26.03 |
| CP-26 | Siniestros | Administrador elimina el registro | 200 | 200, eliminado 8798 | PASA | 19.02 |
| CP-27 | Siniestros | Eliminar un registro que ya no existe | 404 | 404 | PASA | 7.59 |
| CP-28 | Validación | Id no numérico | 400 | 400, id debe ser un entero positivo | PASA | 6.93 |
| CP-29 | Seguridad | Lector intenta entrenar | 403 | 403 | PASA | 26.73 |
| CP-30 | Clúster ML | Entrenamiento K-Means distribuido | 200, 3 nodos, converge | 200, 3 nodos, 17 iter, convergió True, 25.9 ms | PASA | 48.48 |
| CP-31 | Clúster ML | Lector consulta el historial | 200 | 200, 5 entrenamientos | PASA | 32.34 |
| CP-32 | Clúster ML | Métricas del coordinador | 200 | 200, 33 peticiones, 7 goroutines | PASA | 11.88 |
| CP-33 | Seguridad | CORS: origen permitido | 204 con Allow-Origin | 204, ACAO http://localhost:3000 | PASA | 7.1 |
| CP-34 | Seguridad | CORS: origen no permitido | 403 sin Allow-Origin | 403, ACAO None | PASA | 26.1 |
| CP-35 | Seguridad | WebSocket desde origen ajeno | 403 | 403 | PASA | 7.24 |
| CP-36 | Seguridad | Cabeceras de seguridad | nosniff, DENY, no-store | X-Content-Type-Options: nosniff, X-Frame-Options: DENY, Cache-Control: no-store | PASA | 22.75 |
| CP-37 | Seguridad | Cuerpo mayor a 64 KB | 400 | 400 | PASA | 8.34 |
| CP-38 | Seguridad | Token con firma falsificada | 401 | 401 | PASA | 19.38 |
| CP-39 | Seguridad | Token expirado | 401 | 401 | PASA | 5.83 |
| CP-40 | Frontend | La SPA se sirve con CSP | 200 y Content-Security-Policy | 200, CSP presente | PASA | 34.06 |
| CP-41 | Seguridad | Fuerza bruta en el login | 429 aun con la clave correcta | [401, 429, 429, 429, 429, 429] → 429, Retry-After 12 s | PASA | 7.77 |
