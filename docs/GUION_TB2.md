# Guion de la sustentación del TB2 (semana 15), para dos personas

**Material:** `docs/TB2_Presentacion.pptx` (15 diapositivas) y la plataforma RutaSegura funcionando.
**Duración total:** unos 17 minutos (presentación ≈ 10 min y demo ≈ 7 min).
**Reparto:** **Nicole** presenta las diapositivas 1 a 7 y conduce la primera mitad de la demo (lo que ve el usuario). **Ximena** presenta las diapositivas 8 a 15 y conduce la segunda mitad de la demo (administración, clúster y seguridad).

> Cómo leer este guion: lo que está entre comillas se dice en voz alta (no hace falta memorizarlo palabra por palabra, basta con la idea). Lo que está en *[corchetes y cursiva]* es una acción: qué señalar o en qué hacer clic.

---

## Antes de empezar (10 minutos antes, sin público)

```powershell
docker compose up -d --build     # levanta los 7 contenedores
docker compose ps                # todos deben decir "Up"
```

- Abrir en el navegador **http://localhost:3000** (RutaSegura) y dejar la pantalla de login lista.
- Tener abierta una terminal de **PowerShell** en la carpeta del proyecto (para la prueba de seguridad).
- Abrir la presentación en modo presentador (las notas del orador están en cada diapositiva).
- Si el puerto 8080 está ocupado por otra copia del proyecto, detenerla o cambiar `API_PORT` en `.env`.
- Opcional, como chequeo previo: `python scripts/06_pruebas_funcionales.py funcional` debe dar 41/41.

---

# PARTE 1: PRESENTACIÓN

## Diapositiva 1: Portada (Nicole, 30 s)

**Nicole:**
"Buenos días, profesor. Somos Nicole Sihuincha y Ximena Chavarria, y les presentamos nuestro trabajo final: la zonificación y el riesgo de siniestros de tránsito en el Perú.
En la PC3 construimos un K-Means paralelo en Go y en la PC4 lo distribuimos en un clúster de tres nodos con una API concentradora. En este trabajo final llevamos ese sistema al usuario final con una aplicación web, **RutaSegura**, protegimos la API con políticas de seguridad e hicimos una evaluación experimental que responde nuestra pregunta de impacto social con datos reales.
Al final les mostraremos la plataforma funcionando."

## Diapositiva 2: Recordemos el problema (Nicole, 50 s)

**Nicole:**
"Primero, el problema. Trabajamos con **9,105 siniestros de tránsito fatales reales** del Observatorio Nacional de Seguridad Vial, de 2021 a 2025, en los que murieron **10,858 personas**. Con K-Means encontramos **15 zonas de riesgo** en el país.
*[señalar el recuadro de la pregunta]*
Nuestra pregunta de impacto social no cambió desde la PC3: **¿en qué zonas y horas se concentran los siniestros de tránsito fatales en el Perú?**
La respuesta les sirve a la Policía para decidir dónde y cuándo patrullar, al SAMU para ubicar ambulancias y a las municipalidades para señalizar. Lo que nos faltaba era que esa respuesta llegara a esas personas, porque hasta la PC4 el sistema solo se podía usar desde Postman."

## Diapositiva 3: Qué construimos en el TB2 (Nicole, 45 s)

**Nicole:**
"El TB2 pedía cuatro cosas y las hicimos en este orden, sin pasar a la siguiente hasta terminar la anterior.
*[señalar cada tarjeta]*
Uno: un **frontend web**, RutaSegura, con seis vistas pensadas para el usuario final.
Dos: una **API concentradora segura**, con roles, CORS, límite de peticiones y secretos fuera del código.
Tres: una **evaluación experimental** con datos de prueba, pruebas automáticas y experimentos de carga.
Y cuatro: el **informe final**, con las correcciones de la PC4, el tablero Kanban y el reporte de participación."

## Diapositiva 4: Arquitectura final (Nicole, 1 min)

**Nicole:**
"Así queda la arquitectura completa.
*[seguir el diagrama de arriba hacia abajo]*
El usuario solo habla con **nginx**, que le entrega la aplicación web y reenvía las llamadas a la **API en Go**. Como todo sale del mismo servidor, el navegador ve un único sitio, lo que simplifica la seguridad.
La API es el coordinador. Antes de atender cada petición aplica las políticas de seguridad y luego consulta **PostgreSQL**, donde están los siniestros y el historial de entrenamientos, o **Redis**, que guarda en caché las zonas.
Abajo siguen los **tres nodos** de la PC4: cuando entrenamos, cada nodo calcula su parte de K-Means sobre un tercio de los datos y el coordinador junta los resultados.
En total son **siete contenedores**, y todo se levanta con un solo comando: `docker compose up`."

## Diapositiva 5: Usuarios finales y diseño (Nicole, 1 min)

**Nicole:**
"Antes de diseñar pensamos en quién lo va a usar. Identificamos cuatro usuarios:
*[señalar las tarjetas]*
el **analista de la PNP**, que necesita saber dónde y a qué hora patrullar; el **coordinador del SAMU**, que decide dónde dejar ambulancias en espera; el **técnico municipal**, que prioriza señalización; y el **administrador**, que registra siniestros y reentrena el modelo.
Por eso la primera pantalla después del login responde directamente la pregunta, sin que el usuario tenga que buscar.
*[señalar la lista de heurísticas]*
Seguimos las heurísticas de usabilidad de Nielsen y las pautas de accesibilidad WCAG. Por ejemplo, el nivel de riesgo siempre aparece con una palabra, ALTO, MEDIO o BAJO, además del color, para personas con daltonismo. Los errores dicen qué hacer, se pide confirmación antes de eliminar y, como ven a la derecha, la aplicación se adapta al celular."

## Diapositiva 6: La respuesta en la primera pantalla (Nicole, 50 s)

**Nicole:**
"Esta es la vista **Impacto social**, la primera que ve el usuario.
*[señalar los indicadores]*
Arriba están la pregunta y los indicadores: el porcentaje de fallecidos en las cinco zonas más críticas, la franja horaria más peligrosa y la zona número uno.
*[señalar el gráfico]*
El gráfico por hora marca en rojo la franja crítica.
*[señalar la tabla]*
Y abajo, cada zona tiene su propia franja crítica y una **acción sugerida**: patrullaje, ambulancia en espera o control de velocidad.
Estos datos salen de un endpoint nuevo, `/api/resumen`, que calcula todo con los siniestros reales de PostgreSQL y lo guarda en caché en Redis."

## Diapositiva 7: Mapa y consulta de riesgo (Nicole, 45 s)

**Nicole:**
"En el **mapa** se ven las quince zonas. El tamaño de cada círculo depende de los fallecidos. Al elegir una zona aparece su perfil por hora y vemos que no todas se comportan igual: San Martín de Porres tiene su pico al amanecer, por atropellos, y Virú lo tiene al anochecer.
En **Consultar riesgo** se elige un punto o una ciudad y una hora, y la API devuelve la zona y el nivel de riesgo en menos de 100 milisegundos. La tira de 24 horas muestra cómo cambia el riesgo durante el día en ese mismo lugar.
Ahora Ximena les cuenta la parte de administración y de seguridad."

---

## Diapositiva 8: Registro, roles y clúster en vivo (Ximena, 50 s)

**Ximena:**
"Gracias, Nicole. El sistema tiene dos roles. El **administrador** puede registrar un siniestro haciendo clic en el mapa; la API valida que el punto esté dentro del Perú y lo asigna a la zona más cercana.
*[señalar la captura de la izquierda]*
Esto es lo que ve un usuario **lector**: el formulario desaparece y aparece un aviso. Pero ocultar el botón no es la seguridad real. Si un lector intenta escribir directamente en la API, la API responde **403, prohibido**. Lo vamos a mostrar en la demo.
*[señalar la captura de la derecha]*
Y esta es la vista del **clúster**: las métricas llegan cada segundo por WebSocket. Se ven los tres nodos, la latencia de cada endpoint, y desde aquí se puede reentrenar K-Means en los tres nodos."

## Diapositiva 9: Políticas de seguridad (Ximena, 1 min 15 s)

**Ximena:**
"Elegimos las políticas de seguridad a partir del **OWASP API Security Top 10 de 2023**, que es la lista de los riesgos más comunes en APIs.
*[recorrer las seis tarjetas]*
Uno, **autorización por rol**: solo el administrador escribe y el lector recibe un 403.
Dos, **CORS con lista blanca**: solo los sitios autorizados pueden llamar a la API desde un navegador, y el WebSocket también verifica de dónde viene la conexión.
Tres, **límite de peticiones por IP**: 20 por segundo con una ráfaga de 60, y solo 5 intentos de login por minuto contra ataques de fuerza bruta. Si se pasa el límite, la API responde 429.
Cuatro, **límites y validación**: el cuerpo de una petición no puede pasar de 64 KB, las coordenadas deben estar en el Perú y los errores no muestran detalles internos.
Cinco, **cabeceras de seguridad** y una política de contenido en el frontend que bloquea scripts externos.
Y seis, los **secretos están fuera del código**, en un archivo `.env` que no se sube a GitHub, y la base de datos solo escucha en el propio equipo.
*[señalar el recuadro azul]*
Lo más importante: las pruebas **encontraron un defecto real**. En la PC4 un usuario lector podía registrar siniestros. Lo corregimos y ahora la API responde 403."

## Diapositiva 10: Evaluación experimental (Ximena, 1 min)

**Ximena:**
"Para evaluar el sistema preparamos datos de prueba: los siniestros reales, puntos fijos de 17 ciudades, 3,000 puntos aleatorios dentro del Perú y entradas inválidas a propósito, como una hora 25 o coordenadas de Madrid.
*[señalar los cuatro números]*
Los resultados: **41 de 41** pruebas de la API y **19 de 19** pruebas de extremo a extremo, en las que un navegador Chrome automático usa la aplicación como lo haría una persona.
En el experimento del límite enviamos 200 peticiones en 2.6 segundos y se aceptaron **111**, prácticamente lo que predice la teoría, 112. El límite funciona exactamente como lo diseñamos.
*[señalar la tabla]*
Y en carga, con 10 clientes simultáneos, el 99 % de las respuestas tarda menos de **29 milisegundos**, muy por debajo de los 100 que pedía el requisito. Con 50 clientes el 90 % sigue bajo 100 ms; ahí el cuello de botella es que el cliente de pruebas y la API corren en la misma computadora."

## Diapositiva 11: Respuesta, ¿dónde? (Ximena, 45 s)

**Ximena:**
"Ahora, la respuesta a la pregunta. Asignamos cada uno de los 9,105 siniestros reales a su zona.
*[señalar el gráfico]*
Con solo **5 de las 15 zonas** se cubre más de la mitad de los fallecidos: el **56.7 %**. Con 10 zonas se llega al 80 %. Y solo San Martín de Porres, en Lima, reúne casi el **20 %**.
La conclusión práctica es que los recursos no deben repartirse por igual: concentrarlos en pocas zonas cubre la mayoría de las muertes."

## Diapositiva 12: Respuesta, ¿cuándo? (Ximena, 50 s)

**Ximena:**
"Y cuándo. A nivel nacional, la franja más crítica es de **18:00 a 20:59**: concentra el 19.4 % de los siniestros en solo 3 de las 24 horas. Además, el **52.3 %** de los fallecidos ocurre de noche, entre las 6 de la tarde y las 6 de la mañana, y casi la mitad, de viernes a domingo.
*[señalar el mapa de calor]*
Pero este mapa de calor muestra que no todas las zonas siguen el patrón nacional: San Martín de Porres y Salas tienen su pico al amanecer. Por eso el patrullaje debe programarse **zona por zona**, y eso es justamente lo que hace la tabla de recomendaciones de RutaSegura."

## Diapositiva 13: Validación temporal (Ximena, 1 min)

**Ximena:**
"Nos preguntamos si estas zonas solo describen el pasado o si sirven para planificar. Para comprobarlo, definimos las zonas críticas **solo con los datos de 2021 a 2023** y medimos qué pasó en **2024 y 2025**, datos que el modelo nunca vio.
*[recorrer los cuatro números]*
Coinciden **4 de las 5** zonas críticas. Esas zonas explican el **63.3 %** de los fallecidos futuros. La correlación entre los rankings es de **0.70**, una correlación fuerte. Y en la franja horaria aprendida ocurren **1.54 veces** más muertes que en una franja de tres horas elegida al azar.
O sea, la respuesta sirve para decidir dónde y cuándo poner los recursos el próximo año."

## Diapositiva 14: Mejora continua y conclusiones (Ximena, 1 min)

**Ximena:**
"Sobre la mejora continua *[señalar el recuadro de la derecha]*, de la PC4 corregimos el defecto de autorización, el CORS abierto, el WebSocket que no verificaba el origen, las contraseñas escritas en el docker-compose y los errores que mostraban detalles de SQL. En el informe eliminamos textos guía olvidados y corregimos la numeración.
Nuestras conclusiones son cuatro *[recorrer las tarjetas]*:
uno, RutaSegura lleva el modelo al usuario final y responde la pregunta en la primera pantalla;
dos, la API está protegida frente a los riesgos de OWASP y cada política se comprobó con pruebas;
tres, la respuesta se sostiene en el tiempo;
y cuatro, se cumple la latencia de menos de 100 milisegundos.
Como siguientes pasos quedan replicar el coordinador, guardar las contraseñas con bcrypt y usar HTTPS en producción."

## Diapositiva 15: Demo en vivo (Ximena → Nicole, 15 s)

**Ximena:**
"Ahora les mostramos RutaSegura funcionando. Nicole empieza con lo que ve el usuario final."

*[Cambiar al navegador con http://localhost:3000. Dejar la diapositiva 15 lista para volver al cierre.]*

---

# PARTE 2: DEMO EN VIVO (≈ 7 min)

Nicole maneja el teclado en los pasos 1 a 4 y Ximena en los pasos 5 a 8. Quien no maneja el teclado señala la pantalla y está atenta por si algo falla.

## Paso 1: Login con error y login correcto (Nicole, 45 s)

*[Escribir usuario `admin` y contraseña `clave-mala`. Clic en Ingresar.]*

**Nicole:**
"Primero intento entrar con una contraseña incorrecta. El sistema no dice si falló el usuario o la contraseña: dice que los datos son incorrectos, para no darle pistas a un atacante."

*[Escribir `admin` / `admin123`. Ingresar.]*

"Ahora entro como administrador. *[señalar arriba a la derecha]* Aquí se ve mi rol, **Administrador**, y el estado del sistema: **operativo, 3 de 3 nodos**. Al iniciar sesión, la API me entregó un token firmado que dura dos horas y que lleva mi rol adentro; la aplicación lo envía en cada petición."

## Paso 2: Impacto social (Nicole, 1 min)

*[Ya está en la vista Impacto social.]*

**Nicole:**
"Esta es la primera pantalla. Arriba está la pregunta *[señalar]* y debajo la respuesta con los siniestros que están ahora en la base de datos: más de la mitad de los fallecidos en 5 zonas, la franja crítica de 18:00 a 20:59 y San Martín de Porres como la zona número uno."

> Si preguntan por qué aquí sale 56.4 % y en la diapositiva 56.7 %: "La diapositiva usa los 9,105 siniestros del análisis completo; la plataforma usa los 8,791 que están cargados en PostgreSQL con coordenadas válidas. La diferencia es mínima y la conclusión es la misma."

*[Bajar con la rueda del ratón hasta el gráfico por hora y la tabla.]*

"En este gráfico las barras rojas son la franja crítica. *[bajar a la tabla]* Y aquí están las recomendaciones: por ejemplo, para San Martín de Porres, la franja de la mañana y una acción de control peatonal y semaforización, porque predominan los atropellos. Un jefe policial puede leer esto y planificar directamente."

## Paso 3: Mapa de zonas (Nicole, 45 s)

*[Clic en «Ver mapa» de la zona 1.]*

**Nicole:**
"Si quiero ver dónde está la zona, voy al mapa. El mapa se mueve a Lima y a la derecha aparece el detalle: los casos reales, la hora pico a las 5 de la mañana y el gráfico por hora."

*[Clic en la zona 2, Virú, en la lista.]*

"Si elijo Virú, en La Libertad, el pico está al anochecer. Por eso cada zona necesita su propio horario de patrullaje."

## Paso 4: Consultar riesgo (Nicole, 1 min)

*[Clic en «Consultar riesgo aquí» o ir a la vista Consultar riesgo. Lima, hora 19.]*

**Nicole:**
"Ahora imaginemos que el SAMU quiere saber el riesgo en un punto de Lima a las 7 de la noche. *[Consultar]* La respuesta es **RIESGO ALTO**, en la zona 1."

*[Clic en la hora 03:00 de la tira de 24 horas.]*

"En la tira de abajo se ve el riesgo en cada hora del día en el mismo lugar. A las 3 de la madrugada baja."

*[Elegir «Juliaca» en Lugar rápido.]*

"Y si cambio a Juliaca, la API la ubica en otra zona y con otro nivel. *[señalar el pie]* Fíjense en el tiempo: el cálculo en el servidor tarda alrededor de 0.1 ms y la respuesta completa, menos de 100 ms.
Ahora Ximena les muestra la parte del administrador."

## Paso 5: Registrar y eliminar un siniestro (Ximena, 45 s)

*[Ir a la vista Siniestros. Clic en el mini mapa sobre Lima, hora 19, 1 fallecido, departamento LIMA. Registrar.]*

**Ximena:**
"Como administradora puedo registrar un siniestro nuevo. Hago clic en el mapa, pongo la hora y los fallecidos, y lo registro. *[señalar el aviso]* La API validó que el punto está en el Perú y lo asignó automáticamente a la zona 1. Aparece resaltado arriba en la tabla."

*[Clic en Eliminar en esa fila.]*

"Si me equivoqué, lo elimino. El sistema pide confirmación antes de borrar. *[Confirmar]* Listo."

## Paso 6: Clúster en vivo y entrenamiento distribuido (Ximena, 1 min)

*[Ir a la vista Clúster y modelo.]*

**Ximena:**
"Esta vista es para el administrador técnico. Los seis servicios están en verde: la API, PostgreSQL, Redis y los tres nodos. *[señalar el chip «en vivo»]* Estas métricas llegan cada segundo por WebSocket, sin recargar la página. *[señalar la tabla]* Aquí está la latencia de cada endpoint, todas por debajo de 100 ms."

*[Dejar k = 15. Clic en «Entrenar en el clúster».]*

"Ahora reentreno K-Means en el clúster. El coordinador envía los centroides a los tres nodos, cada uno calcula su parte sobre un tercio de los datos y el coordinador junta los resultados. *[señalar el resultado]* Convergió en unas 17 iteraciones y en milisegundos, y queda guardado en el historial en PostgreSQL."

> **Opcional, si hay tiempo (tolerancia a fallos):** en la terminal, `docker compose stop nodo3`. "Si apago un nodo, la tarjeta se pone en rojo y arriba dice *sistema degradado, 2 de 3 nodos*. Si intento entrenar, la API responde error 503 en lugar de dar un resultado incompleto." Después: `docker compose start nodo3`.

## Paso 7: Seguridad (Ximena, 1 min 15 s)

*[Clic en Salir. Entrar con `analista` / `analista123`. Ir a Siniestros.]*

**Ximena:**
"Ahora entro como **analista**, que tiene rol de lector. En Siniestros ya no aparece el formulario, solo un aviso con un candado. Pero, como dijimos, la seguridad real está en la API. Lo pruebo desde la terminal."

*[Cambiar a PowerShell y pegar los comandos uno por uno.]*

```powershell
# 1) El lector intenta registrar un siniestro directamente en la API → 403
$TL = (curl.exe -s -X POST http://localhost:8080/api/login -d '{\"usuario\":\"analista\",\"clave\":\"analista123\"}' | ConvertFrom-Json).token
curl.exe -s -X POST http://localhost:8080/api/siniestros -H "Authorization: Bearer $TL" -d '{\"lat\":-12,\"lon\":-77,\"hora\":1,\"fallecidos\":1,\"departamento\":\"LIMA\"}'
```

"Con el token del lector intento registrar un siniestro y la API responde **403**: *su rol no tiene permiso para esta operación*."

```powershell
# 2) Un sitio web no autorizado intenta usar la API → 403 (CORS)
curl.exe -s -o NUL -w "%{http_code}\n" -X OPTIONS -H "Origin: http://evil.com" -H "Access-Control-Request-Method: POST" http://localhost:8080/api/siniestros
```

"Si un sitio web que no está en la lista blanca intenta usar la API, también recibe **403**."

```powershell
# 3) Fuerza bruta en el login → 401 401 401 401 y luego 429
1..7 | % { curl.exe -s -o NUL -w "%{http_code} " -X POST http://localhost:8080/api/login -d '{\"usuario\":\"admin\",\"clave\":\"x\"}' }
```

"Y si alguien intenta adivinar la contraseña, los primeros intentos dan **401**, y a partir del quinto la API lo bloquea con **429, demasiadas solicitudes**."

> Si la API está en otro puerto (por ejemplo 8081 en `.env`), cambiar `8080` por ese puerto en los tres comandos.
> El bloqueo del login dura un minuto. Si después necesitan volver a entrar como admin, esperen un minuto o ejecuten `docker compose restart api`.

## Paso 8: Cierre (Nicole y Ximena, 30 s)

*[Volver a la presentación, diapositiva 15.]*

**Nicole:**
"En resumen, RutaSegura responde dónde y cuándo mueren las personas en las vías del Perú y qué hacer en cada zona, con datos reales y sobre un clúster distribuido en Go."

**Ximena:**
"Y lo hace con una API protegida y probada: 41 de 41 pruebas de la API, 19 de 19 de la interfaz y una validación que muestra que las zonas sirven para planificar el futuro. Todo el código, el informe y las evidencias están en el repositorio. Muchas gracias; quedamos atentas a sus preguntas."

---

## Si algo falla durante la demo

| Qué pasa | Qué decir y hacer |
|---|---|
| La página no carga | "Un momento, verifico los contenedores." → `docker compose ps`; si `web` o `api` no está Up: `docker compose up -d` |
| Arriba dice «API no disponible» | `docker compose logs api` y esperar a que diga «API lista» |
| Sale «Demasiadas solicitudes» | "Justo es el límite de peticiones que explicamos." Esperar los segundos indicados o `docker compose restart api` |
| El mapa sale gris | "No hay internet para el fondo del mapa; las zonas y los datos funcionan igual." |
| Se cerró la sesión | El token dura 2 horas: volver a entrar |
| Nada funciona | Mostrar las capturas de `docs/evidencias_tb2/capturas/` (las 11 capturas cubren toda la demo) |

## Preguntas probables

Las respuestas cortas a las 13 preguntas más probables del profesor (por qué no usamos React, cómo funciona el límite de peticiones, qué pasa si alguien cambia el rol en el navegador, por qué el p95 pasa de 100 ms con 50 clientes, etc.) están al final de `docs/GUION_DEFENSA.md`, en la sección **TB2: Sustentación final**. Conviene repartirlas así: **Nicole** responde las de frontend, diseño y arquitectura, y **Ximena** las de seguridad, pruebas y resultados.
