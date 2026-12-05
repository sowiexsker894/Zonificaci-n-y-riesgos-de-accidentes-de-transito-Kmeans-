"""Genera docs/TB2_Presentacion.pptx (sustentación del TB2, semana 15).

Mismo diseño que la presentación de la PC4: Poppins, azul #418CFF, fondo #FAFAFA,
tarjetas blancas con borde negro fino e ilustraciones de línea (docs/ppt_assets).
Cada diapositiva trae notas del orador. Uso: python scripts/09_ppt_tb2.py
"""
import json
import os

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Cm, Pt

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(RAIZ, "docs")
CAP = os.path.join(DOCS, "evidencias_tb2", "capturas")
GRA = os.path.join(DOCS, "graficos")
ILU = os.path.join(DOCS, "ppt_assets")
OUT = os.path.join(DOCS, "TB2_Presentacion.pptx")

AZUL, NEGRO, GRIS, BLANCO, CELESTE, FONDO = "418CFF", "111111", "444444", "FFFFFF", "CFE0FF", "FAFAFA"
FUENTE = "Poppins"

imp = json.load(open(os.path.join(DOCS, "evidencias_tb2", "impacto_social.json"), encoding="utf-8"))

prs = Presentation()
prs.slide_width, prs.slide_height = Cm(33.867), Cm(19.05)
BLANK = prs.slide_layouts[6]


def rgb(h):
    return RGBColor.from_string(h)


def caja(s, x, y, w, h, relleno=BLANCO, borde=NEGRO, radio=0.07, grosor=1.0):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(x), Cm(y), Cm(w), Cm(h))
    sh.adjustments[0] = radio
    sh.shadow.inherit = False
    if relleno:
        sh.fill.solid(); sh.fill.fore_color.rgb = rgb(relleno)
    else:
        sh.fill.background()
    if borde:
        sh.line.color.rgb = rgb(borde); sh.line.width = Pt(grosor)
    else:
        sh.line.fill.background()
    return sh


def texto(s, x, y, w, h, parrafos, tam=13, color=NEGRO, negrita=False, alin=PP_ALIGN.LEFT, ancla=MSO_ANCHOR.TOP, esp=4):
    """parrafos: str o lista de str / (str, dict) con claves tam, color, negrita."""
    tb = s.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = ancla
    for m in ("margin_left", "margin_right"):
        setattr(tf, m, Cm(0.13))
    tf.margin_top = tf.margin_bottom = Cm(0.05)
    if isinstance(parrafos, str):
        parrafos = [parrafos]
    for i, p in enumerate(parrafos):
        t, o = (p, {}) if isinstance(p, str) else p
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = alin
        par.space_after = Pt(esp)
        r = par.add_run()
        r.text = t
        f = r.font
        f.name = FUENTE
        f.size = Pt(o.get("tam", tam))
        f.bold = o.get("negrita", negrita)
        f.color.rgb = rgb(o.get("color", color))
    return tb


def imagen(s, ruta, x, y, w=None, h=None, marco=True):
    """Coloca la imagen dentro de la caja (x, y, w, h) conservando la proporción y centrada."""
    iw, ih = Image.open(ruta).size
    if w and h:
        esc = min(w / iw, h / ih)
        ww, hh = iw * esc, ih * esc
        x, y = x + (w - ww) / 2, y + (h - hh) / 2
    elif w:
        ww, hh = w, w * ih / iw
    else:
        ww, hh = h * iw / ih, h
    if marco:
        caja(s, x - 0.12, y - 0.12, ww + 0.24, hh + 0.24, radio=0.02)
    s.shapes.add_picture(ruta, Cm(x), Cm(y), Cm(ww), Cm(hh))


def diapositiva(titulo, notas, barra="izq", chip="Zonificación de siniestros · TB2"):
    s = prs.slides.add_slide(BLANK)
    bg = s.background.fill
    bg.solid(); bg.fore_color.rgb = rgb(FONDO)
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(0 if barra == "izq" else 33.07), 0, Cm(0.8), prs.slide_height)
    r.fill.solid(); r.fill.fore_color.rgb = rgb(AZUL); r.line.fill.background(); r.shadow.inherit = False
    caja(s, 13.7, 0.76, 6.47, 0.76, relleno=None, radio=0.5, grosor=0.75)
    texto(s, 13.7, 0.76, 6.47, 0.76, chip, tam=8.5, alin=PP_ALIGN.CENTER, ancla=MSO_ANCHOR.MIDDLE)
    if titulo:
        texto(s, 2.3, 2.1, 29.5, 2.4, titulo.upper(), tam=28, negrita=True, ancla=MSO_ANCHOR.MIDDLE)
    s.notes_slide.notes_text_frame.text = notas
    return s


def dato(s, x, y, w, h, cifra, desc, azul=False, tam=24):
    caja(s, x, y, w, h, relleno=AZUL if azul else BLANCO)
    texto(s, x + 0.25, y + 0.25, w - 0.5, h * 0.45, cifra, tam=tam, negrita=True, color=BLANCO if azul else AZUL)
    texto(s, x + 0.35, y + h * 0.5, w - 0.6, h * 0.48, desc, tam=11, color=BLANCO if azul else GRIS)


def punto(s, x, y, w, h, n, titulo, cuerpo, azul=False, tam_t=14.5, tam_c=12.5):
    caja(s, x, y, w, h, relleno=AZUL if azul else BLANCO)
    o = s.shapes.add_shape(MSO_SHAPE.OVAL, Cm(x + 0.5), Cm(y + 0.45), Cm(1.1), Cm(1.1))
    o.fill.solid(); o.fill.fore_color.rgb = rgb(BLANCO if azul else CELESTE); o.line.fill.background(); o.shadow.inherit = False
    texto(s, x + 0.5, y + 0.45, 1.1, 1.1, str(n), tam=13, negrita=True, color=AZUL, alin=PP_ALIGN.CENTER, ancla=MSO_ANCHOR.MIDDLE)
    c = BLANCO if azul else NEGRO
    texto(s, x + 2.2, y + 0.35, w - 2.6, h - 0.5, [(titulo, {"tam": tam_t, "negrita": True, "color": c}), (cuerpo, {"tam": tam_c, "color": c})])


def ilus(s, n, x, y, w=None, h=None):
    imagen(s, os.path.join(ILU, f"ilus_{n}.png"), x, y, w, h, marco=False)


# ------------------------------------------------------------------ 1. Portada
s = diapositiva(None, barra="der", notas=(
    "Buenas. Somos Nicole Sihuincha y Ximena Chavarria. En la PC3 construimos un K-Means paralelo en Go y en la PC4 lo "
    "distribuimos en un clúster de tres nodos con una API concentradora. En este trabajo final llevamos ese sistema al "
    "usuario final: una aplicación web, RutaSegura, con políticas de seguridad en la API y una evaluación experimental "
    "que responde la pregunta de impacto social con datos reales."))
texto(s, 2.3, 2.5, 19.3, 8.1, "ZONIFICACIÓN Y RIESGO DE SINIESTROS DE TRÁNSITO EN EL PERÚ", tam=34, negrita=True, color=AZUL, ancla=MSO_ANCHOR.BOTTOM)
texto(s, 2.3, 10.7, 18.8, 2.3, "TB2 · RutaSegura: frontend web, API segura y evaluación experimental del K-Means distribuido en Go", tam=15)
caja(s, 2.3, 13.8, 15.7, 1.0, relleno=None, radio=0.5, grosor=0.75)
texto(s, 2.3, 13.8, 15.7, 1.0, "Nicole Sihuincha Schermuly · Ximena Chavarria Barrios", tam=10.5, alin=PP_ALIGN.CENTER, ancla=MSO_ANCHOR.MIDDLE)
texto(s, 2.3, 15.4, 19.3, 2.3, "1ACC0065 Programación Concurrente y Distribuida · UPC | Trabajo final · Semana 15", tam=10.5, color=GRIS)
ilus(s, 1, 22.4, 4.4, 9.7, 10.0)

# ------------------------------------------------------------------ 2. Problema y pregunta
d = imp["datos"]
s = diapositiva("Recordemos el problema", notas=(
    f"Usamos {d['siniestros_reales']:,} siniestros fatales reales del Observatorio Nacional de Seguridad Vial entre 2021 y 2025, "
    f"con {d['fallecidos']:,} fallecidos. La pregunta de impacto social no cambió desde la PC3: en qué zonas y horas se concentran "
    "estas muertes, para que la Policía, el SAMU y las municipalidades pongan sus recursos donde y cuando más se necesitan. "
    "Lo que faltaba era que esa respuesta llegara a quienes toman decisiones."))
dato(s, 2.3, 5.2, 6.5, 4.2, f"{d['siniestros_reales']:,}", "siniestros fatales reales ONSV-MTC (2021-2025)")
dato(s, 9.3, 5.2, 6.5, 4.2, f"{d['fallecidos']:,}", "fallecidos en esos siniestros")
dato(s, 16.3, 5.2, 6.5, 4.2, "15 zonas", "de riesgo halladas por K-Means distribuido", azul=True)
caja(s, 2.3, 10.2, 20.5, 5.6)
texto(s, 2.8, 10.5, 19.5, 5.2, [("Pregunta de impacto social", {"tam": 15, "negrita": True, "color": AZUL}),
                                ("¿En qué zonas y horas se concentran los siniestros de tránsito fatales en el Perú?", {"tam": 19, "negrita": True}),
                                ("Beneficiarios: PNP (patrullaje), SAMU (ubicación de ambulancias), municipalidades y peatones.", {"tam": 12, "color": GRIS})])
ilus(s, 2, 24.4, 3.8, 7.8, 12.2)

# ------------------------------------------------------------------ 3. Qué pedía el TB2
s = diapositiva("Qué construimos en el TB2", notas=(
    "Al terminar la PC4 teníamos el clúster y la API, pero solo se podían usar con Postman. El TB2 pedía cuatro cosas y "
    "las hicimos en ese orden, sin pasar a la siguiente hasta terminar la anterior: primero el frontend; segundo, las "
    "políticas de seguridad de la API; tercero, la evaluación experimental con datos de prueba y la respuesta a la "
    "pregunta; y cuarto, el informe final con las correcciones de la PC4."))
punto(s, 2.3, 5.0, 14.5, 5.4, 1, "Frontend web RutaSegura", "SPA con seis vistas para el usuario final, servida por nginx en el mismo origen que la API.", tam_t=18, tam_c=15)
punto(s, 17.3, 5.0, 14.5, 5.4, 2, "API concentradora segura", "Roles, CORS con lista blanca, rate limiting, origen del WebSocket, cabeceras y secretos en .env.", azul=True, tam_t=18, tam_c=15)
punto(s, 2.3, 11.0, 14.5, 5.4, 3, "Evaluación experimental", "41 pruebas de API, 19 pruebas E2E, experimentos de carga y de límite de tasa y validación temporal.", tam_t=18, tam_c=15)
punto(s, 17.3, 11.0, 14.5, 5.4, 4, "Informe y mejora continua", "Secciones 3.12 a 3.16, correcciones de la PC4, Kanban y reporte de participación.", tam_t=18, tam_c=15)

# ------------------------------------------------------------------ 4. Arquitectura
s = diapositiva("Arquitectura final", notas=(
    "Esta es la arquitectura completa. El navegador solo habla con nginx, que sirve la aplicación y reenvía /api y /ws a la "
    "API en Go. Así todo está en el mismo origen. La API aplica las políticas de seguridad antes de cada petición: cabeceras, "
    "CORS, límite de tasa y autenticación con roles. Detrás siguen los tres nodos que ejecutan el MAP de K-Means por TCP, "
    "PostgreSQL para los datos y Redis como caché. Todo se levanta con un solo docker compose up: siete contenedores."))
imagen(s, os.path.join(GRA, "tb2_arquitectura.png"), 2.3, 4.9, 20.5, 12.8)
texto(s, 23.6, 5.0, 8.6, 12.5, [("7 contenedores", {"tam": 20, "negrita": True, "color": AZUL}),
                                ("web (nginx) · api · nodo1-3 · postgres · redis", {"tam": 12, "color": GRIS}),
                                ("Mismo origen", {"tam": 16, "negrita": True}),
                                ("nginx sirve la SPA y reenvía /api y /ws: el navegador ve un único sitio.", {"tam": 12, "color": GRIS}),
                                ("Un comando", {"tam": 16, "negrita": True}),
                                ("cp .env.example .env\ndocker compose up -d --build", {"tam": 12, "color": GRIS})], esp=6)

# ------------------------------------------------------------------ 5. Usuarios y UX
s = diapositiva("Usuarios finales y diseño centrado en ellos", notas=(
    "Diseñamos para cuatro usuarios: el analista de tránsito de la PNP decide dónde y a qué hora patrullar; el coordinador del "
    "SAMU, dónde dejar ambulancias en espera; el técnico municipal, qué señalizar; y el administrador registra siniestros y "
    "reentrena el modelo. Por eso la primera pantalla después del login responde directamente la pregunta. Aplicamos las "
    "heurísticas de Nielsen y WCAG 2.2: el riesgo siempre lleva texto además del color, hay navegación con teclado, la app se "
    "adapta al celular y los errores dicen qué hacer."))
for i, (u, n) in enumerate([("Analista PNP / UPIAT", "dónde y a qué hora patrullar"),
                            ("Coordinador SAMU", "dónde dejar ambulancias en espera"),
                            ("Técnico municipal", "qué señalizar según el tipo de siniestro"),
                            ("Administrador MTC / ONSV", "registrar siniestros y reentrenar")]):
    caja(s, 2.3, 5.0 + i * 3.0, 13.0, 2.6, relleno=AZUL if i == 0 else BLANCO)
    c = BLANCO if i == 0 else NEGRO
    texto(s, 2.8, 5.25 + i * 3.0, 12.2, 2.2, [(u, {"tam": 14, "negrita": True, "color": c}), (n, {"tam": 12, "color": c})], esp=2)
texto(s, 16.2, 5.0, 8.4, 12.0, [("Heurísticas aplicadas", {"tam": 15, "negrita": True, "color": AZUL}),
                                ("• Respuesta en la primera pantalla", {"tam": 12}),
                                ("• Estado del sistema siempre visible", {"tam": 12}),
                                ("• Errores con causa y solución", {"tam": 12}),
                                ("• Confirmación antes de eliminar", {"tam": 12}),
                                ("• Riesgo con color y palabra", {"tam": 12}),
                                ("• Teclado, aria-live y foco visible", {"tam": 12}),
                                ("• Diseño adaptable al celular", {"tam": 12})], esp=5)
imagen(s, os.path.join(CAP, "11_movil_impacto.png"), 25.7, 4.9, 6.2, 12.9)

# ------------------------------------------------------------------ 6. Impacto social en la app
s = diapositiva("RutaSegura: la respuesta en la primera pantalla", notas=(
    "Esta es la vista Impacto social. Arriba está la pregunta y debajo la respuesta con los siniestros reales guardados en "
    "PostgreSQL: cinco de las quince zonas concentran más de la mitad de los fallecidos, y la franja más crítica del país es de "
    "18:00 a 20:59. El gráfico por hora marca en rojo esa franja. Más abajo, una tabla da a cada zona su propia franja crítica "
    "y una acción sugerida: patrullaje, ambulancia en espera o control de velocidad. Los datos vienen del endpoint nuevo "
    "/api/resumen, que se guarda en caché en Redis y se invalida cuando se registra un siniestro."))
imagen(s, os.path.join(CAP, "03_impacto_social.png"), 2.3, 4.8, 20.0, 12.6)
texto(s, 23.3, 4.9, 8.9, 12.6, [("GET /api/resumen", {"tam": 15, "negrita": True, "color": AZUL}),
                                ("Siniestros reales de PostgreSQL, en caché en Redis.", {"tam": 12, "color": GRIS}),
                                ("KPIs", {"tam": 15, "negrita": True}),
                                ("% de fallecidos en el top 5, franja crítica y zona n.° 1.", {"tam": 12, "color": GRIS}),
                                ("Recomendaciones", {"tam": 15, "negrita": True}),
                                ("Por zona: franja crítica, tipo de siniestro y acción sugerida.", {"tam": 12, "color": GRIS})], esp=6)

# ------------------------------------------------------------------ 7. Mapa y consulta
s = diapositiva("Mapa de zonas y consulta de riesgo", notas=(
    "En el mapa se ven las quince zonas, con un tamaño proporcional a los fallecidos. Al elegir una zona aparece su perfil por "
    "hora: San Martín de Porres tiene su pico al amanecer por atropellos, mientras que Virú lo tiene al anochecer. En Consultar "
    "riesgo se elige un punto o una ciudad y una hora, y la API devuelve la zona y el nivel de riesgo en menos de 100 ms. La "
    "tira de 24 horas muestra cómo cambia el riesgo durante el día en ese mismo lugar."))
imagen(s, os.path.join(CAP, "05_mapa_zonas.png"), 2.3, 4.9, 14.6, 9.4)
imagen(s, os.path.join(CAP, "06_consultar_riesgo.png"), 17.4, 4.9, 14.6, 9.4)
texto(s, 2.3, 14.8, 14.6, 3.0, [("Mapa de zonas (Leaflet)", {"tam": 14, "negrita": True}),
                                ("15 zonas; cada una con su perfil horario y sus casos reales.", {"tam": 12, "color": GRIS})])
texto(s, 17.4, 14.8, 14.6, 3.0, [("Consultar riesgo (POST /api/predict)", {"tam": 14, "negrita": True}),
                                 ("Zona y nivel ALTO / MEDIO / BAJO, y el riesgo en cada una de las 24 horas.", {"tam": 12, "color": GRIS})])

# ------------------------------------------------------------------ 8. Siniestros, roles y clúster
s = diapositiva("Registro, roles y clúster en vivo", notas=(
    "Ximena: el administrador registra siniestros haciendo clic en el mapa. La API valida que el punto esté en el Perú y lo "
    "asigna a la zona más cercana. A la izquierda se ve lo que ve un usuario lector: el formulario desaparece y hay un aviso. "
    "Pero ocultarlo no es la seguridad: la API también responde 403 si un lector intenta escribir. A la derecha está la vista "
    "del clúster: las métricas llegan cada segundo por WebSocket, se ven los tres nodos y la latencia por endpoint, y desde aquí "
    "se reentrena K-Means en los tres nodos."))
imagen(s, os.path.join(CAP, "10_lector_siniestros.png"), 2.3, 4.9, 14.6, 9.4)
imagen(s, os.path.join(CAP, "09_cluster_vivo.png"), 17.4, 4.9, 14.6, 9.4)
texto(s, 2.3, 14.8, 14.6, 3.0, [("Rol lector", {"tam": 14, "negrita": True}),
                                ("La interfaz oculta el registro; la API responde 403 si lo intenta.", {"tam": 12, "color": GRIS})])
texto(s, 17.4, 14.8, 14.6, 3.0, [("Clúster y modelo", {"tam": 14, "negrita": True}),
                                 ("WebSocket con métricas cada 1 s y entrenamiento distribuido en 3 nodos.", {"tam": 12, "color": GRIS})])

# ------------------------------------------------------------------ 9. Seguridad
s = diapositiva("Políticas de seguridad de la API", notas=(
    "Elegimos las políticas a partir del OWASP API Security Top 10 de 2023. Uno: autorización por rol; el administrador escribe "
    "y el lector solo lee. Dos: CORS con lista blanca, y el WebSocket verifica el origen para evitar el secuestro entre sitios. "
    "Tres: limitación de tasa con token bucket por IP, de 20 peticiones por segundo con ráfaga de 60, y 5 intentos de login por "
    "minuto contra la fuerza bruta. Cuatro: límites y validación; cuerpos de hasta 64 KB, coordenadas dentro del Perú y errores "
    "sin detalles internos. Cinco: cabeceras de seguridad y CSP en el frontend. Seis: secretos en .env, y Postgres y Redis solo "
    "escuchan en el propio equipo. Lo importante es que las pruebas encontraron un defecto real: en la PC4 un lector podía "
    "registrar siniestros. Lo corregimos."))
pol = [("Roles admin / lector", "Escribir requiere admin; un lector recibe 403. (API5:2023)"),
       ("CORS y origen del WebSocket", "Lista blanca ALLOWED_ORIGINS; otro origen recibe 403. (API8)"),
       ("Rate limiting por IP", "Token bucket 20 req/s, ráfaga 60; login 5/min → 429 + Retry-After. (API4)"),
       ("Límites y validación", "Cuerpo ≤ 64 KB, coordenadas en el Perú, id numérico, errores genéricos."),
       ("Cabeceras y CSP", "nosniff, X-Frame-Options DENY, no-store; CSP default-src 'self'."),
       ("Secretos fuera del código", "JWT_SECRET y la clave de Postgres en .env; BD solo en 127.0.0.1.")]
for i, (t, c) in enumerate(pol):
    col, fil = i % 2, i // 2
    punto(s, 2.3 + col * 11.4, 4.9 + fil * 4.2, 11.0, 3.9, i + 1, t, c, azul=(i == 0), tam_t=13.5, tam_c=11.5)
caja(s, 25.4, 4.9, 6.6, 12.3, relleno=AZUL)
texto(s, 25.8, 5.3, 5.9, 11.6, [("Defecto encontrado", {"tam": 15, "negrita": True, "color": BLANCO}),
                                ("La prueba E2E detectó que un lector podía registrar siniestros (201).", {"tam": 12, "color": BLANCO}),
                                ("Ahora: 403", {"tam": 24, "negrita": True, "color": BLANCO}),
                                ("9 pruebas unitarias de seguridad en Go.", {"tam": 12, "color": BLANCO})], esp=8)

# ------------------------------------------------------------------ 10. Evaluación experimental
s = diapositiva("Evaluación experimental", notas=(
    "Para la evaluación preparamos siete conjuntos de datos de prueba: los siniestros reales, puntos fijos de 17 ciudades, "
    "3,000 puntos aleatorios en el Perú y entradas inválidas. Los resultados: 41 de 41 pruebas de la API y 19 de 19 pruebas "
    "de extremo a extremo con Chrome. En el experimento de límite de tasa enviamos 200 peticiones en 2.6 segundos: se aceptaron "
    "111, prácticamente lo que predice la teoría del token bucket, 112. En carga, con 10 clientes simultáneos el p99 es de 29 ms; "
    "con 50 clientes el 90 % sigue por debajo de 100 ms, y el límite es el equipo de pruebas, porque cliente y API comparten CPU."))
dato(s, 2.3, 4.9, 7.0, 3.9, "41 / 41", "pruebas funcionales y de seguridad de la API", azul=True)
dato(s, 9.8, 4.9, 7.0, 3.9, "19 / 19", "pruebas E2E del frontend en Chrome headless")
dato(s, 17.3, 4.9, 7.0, 3.9, "111 / 200", "aceptadas por el rate limit (teoría: 112)")
dato(s, 24.8, 4.9, 7.0, 3.9, "29 ms", "p99 de /api/predict con 10 clientes")
tb = s.shapes.add_table(4, 6, Cm(2.3), Cm(9.6), Cm(20.5), Cm(4.4)).table
filas = [["Clientes", "req/s", "p50 (ms)", "p95 (ms)", "p99 (ms)", "% < 100 ms"],
         ["1", "82.5", "7.81", "28.53", "30.82", "100.0"],
         ["10", "677.0", "13.61", "20.02", "29.27", "99.67"],
         ["50", "643.5", "66.31", "109.89", "130.33", "90.33"]]
for r, fila in enumerate(filas):
    for c, v in enumerate(fila):
        cel = tb.cell(r, c)
        cel.fill.solid(); cel.fill.fore_color.rgb = rgb(AZUL if r == 0 else BLANCO)
        cel.text = v
        p = cel.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        f = p.runs[0].font
        f.name, f.size, f.bold = FUENTE, Pt(12), r == 0
        f.color.rgb = rgb(BLANCO if r == 0 else NEGRO)
texto(s, 2.3, 14.3, 20.5, 3.4, [("Experimento E2: 3,000 predicciones por nivel de concurrencia.", {"tam": 12, "negrita": True}),
                                ("Medido desde el cliente; el cálculo dentro de la API es de ~0.1 ms.", {"tam": 11.5, "color": GRIS})])
texto(s, 23.6, 9.6, 8.4, 8.0, [("Datos de prueba", {"tam": 15, "negrita": True, "color": AZUL}),
                               ("• 9,105 siniestros reales", {"tam": 12}),
                               ("• 8,791 en PostgreSQL", {"tam": 12}),
                               ("• 17 puntos fijos de ciudades", {"tam": 12}),
                               ("• 3,000 puntos aleatorios", {"tam": 12}),
                               ("• 12 entradas inválidas", {"tam": 12}),
                               ("• Partición 2021-23 / 2024-25", {"tam": 12})], esp=4)

# ------------------------------------------------------------------ 11. Dónde
p1 = imp["P1_donde"]
s = diapositiva("Respuesta: ¿dónde?", notas=(
    f"Ahora la respuesta a la pregunta. Asignamos cada uno de los {d['siniestros_reales']:,} siniestros reales a su zona. Con solo "
    f"{p1['zonas_para_50pct_fallecidos']} de las 15 zonas se cubre la mitad de los fallecidos; exactamente, el {p1['pct_fallecidos_top5']} %. Con "
    f"{p1['zonas_para_80pct_fallecidos']} zonas se llega al 80 %. Solo San Martín de Porres, en Lima, reúne casi el 20 %. Es decir, los "
    "recursos no deben repartirse por igual: concentrarlos en pocas zonas cubre la mayoría de las muertes."))
imagen(s, os.path.join(GRA, "tb2_pareto_zonas.png"), 2.3, 4.9, 20.5, 12.6)
dato(s, 23.6, 4.9, 8.4, 3.9, f"{p1['pct_fallecidos_top5']} %", "de los fallecidos en 5 de 15 zonas", azul=True)
dato(s, 23.6, 9.2, 8.4, 3.9, f"{p1['zonas_para_80pct_fallecidos']} zonas", "concentran el 80 % de los fallecidos")
dato(s, 23.6, 13.5, 8.4, 3.9, "19.8 %", "solo en San Martín de Porres (Lima)")

# ------------------------------------------------------------------ 12. Cuándo
s = diapositiva("Respuesta: ¿cuándo?", notas=(
    "Y cuándo. A nivel nacional, la franja más crítica es de 18:00 a 20:59: concentra el 19.4 % de los siniestros en solo 3 de "
    "las 24 horas, y el 52.3 % de los fallecidos ocurre entre las 6 de la tarde y las 6 de la mañana. De viernes a domingo ocurre "
    "el 49.4 %. Pero el mapa de calor muestra que no todas las zonas siguen el patrón nacional: San Martín de Porres y Salas tienen "
    "su pico al amanecer. Por eso el patrullaje debe programarse zona por zona, y eso es lo que muestra la tabla de "
    "recomendaciones de RutaSegura."))
imagen(s, os.path.join(GRA, "tb2_horas_nacional.png"), 2.3, 4.9, 14.6, 6.9)
imagen(s, os.path.join(GRA, "tb2_heatmap_zona_hora.png"), 17.4, 4.9, 14.6, 6.9)
dato(s, 2.3, 12.6, 7.2, 4.8, "18:00-20:59", "franja nacional más crítica (19.4 % en 3 h)", azul=True, tam=20)
dato(s, 9.9, 12.6, 7.0, 4.8, "52.3 %", "de los fallecidos entre las 18:00 y las 06:00", tam=22)
dato(s, 17.4, 12.6, 7.0, 4.8, "49.4 %", "de los fallecidos de viernes a domingo", tam=22)
caja(s, 24.8, 12.6, 7.2, 4.8)
texto(s, 25.2, 12.9, 6.5, 4.3, [("Cada zona tiene su hora", {"tam": 13, "negrita": True, "color": AZUL}),
                                ("San Martín de Porres y Salas: pico al amanecer.", {"tam": 11.5, "color": GRIS})])

# ------------------------------------------------------------------ 13. Validación temporal
s = diapositiva("¿Sirve para el futuro? Validación temporal", notas=(
    "La pregunta de fondo es si estas zonas sirven para planificar, es decir, si anticipan dónde ocurrirán los siniestros futuros. "
    "Para comprobarlo definimos las zonas y franjas críticas usando solo 2021 a 2023 y medimos sobre 2024 y 2025, datos que no se "
    "usaron. Coinciden 4 de las 5 zonas críticas; esas zonas explican el 63.3 % de los fallecidos futuros; la correlación de "
    "Spearman del ranking es 0.70, y la franja aprendida concentra 1.54 veces más muertes que una franja de tres horas al azar. "
    "Por eso la respuesta no solo describe el pasado: sirve para decidir."))
imagen(s, os.path.join(GRA, "tb2_validacion_temporal.png"), 2.3, 4.9, 20.5, 12.6)
dato(s, 23.6, 4.9, 8.4, 2.95, "63.3 %", "de los fallecidos de 2024-25 en las 5 zonas de 2021-23", azul=True, tam=20)
dato(s, 23.6, 8.1, 8.4, 2.95, "4 de 5", "zonas críticas coinciden en ambos periodos", tam=20)
dato(s, 23.6, 11.3, 8.4, 2.95, "ρ = 0.70", "correlación de Spearman entre rankings", tam=20)
dato(s, 23.6, 14.5, 8.4, 2.95, "× 1.54", "más muertes en la franja aprendida que al azar", tam=20)

# ------------------------------------------------------------------ 14. Mejora continua y conclusiones
s = diapositiva("Mejora continua y conclusiones", notas=(
    "Sobre la mejora continua: de la PC4 corregimos el defecto de autorización, el CORS abierto, el WebSocket sin verificar el "
    "origen, los secretos escritos en el compose y los errores que mostraban detalles de SQL. En el informe eliminamos textos guía "
    "olvidados y arreglamos la numeración. Conclusiones: uno, RutaSegura lleva el modelo al usuario final y responde la pregunta en "
    "la primera pantalla; dos, la API está protegida frente a los riesgos del OWASP y cada política se comprobó con pruebas; tres, "
    "la respuesta se sostiene en el tiempo; cuatro, la latencia cumple los 100 ms. Queda pendiente replicar el coordinador y "
    "guardar las contraseñas con bcrypt."))
con = [("RutaSegura lleva el modelo al usuario final", "La pregunta se responde en la primera pantalla, con datos reales."),
       ("La API concentradora está protegida y probada", "6 políticas OWASP; 41/41 pruebas de API y 19/19 E2E."),
       ("La respuesta se sostiene en el tiempo", "Las zonas de 2021-23 explican el 63.3 % de los fallecidos de 2024-25."),
       ("Cumple la latencia", "p99 de 29 ms con 10 clientes; cálculo de 0.1 ms dentro de la API.")]
for i, (t, c) in enumerate(con):
    punto(s, 2.3, 4.9 + i * 3.15, 19.5, 2.9, i + 1, t, c, azul=(i == 0), tam_t=14, tam_c=11.5)
caja(s, 22.6, 4.9, 9.4, 12.4)
texto(s, 23.0, 5.2, 8.7, 11.9, [("Corregido de la PC4", {"tam": 14, "negrita": True, "color": AZUL}),
                                ("• Lector podía escribir", {"tam": 11.5}),
                                ("• CORS abierto", {"tam": 11.5}),
                                ("• WebSocket sin verificar origen", {"tam": 11.5}),
                                ("• Secretos en el compose", {"tam": 11.5}),
                                ("• Errores con detalle de SQL", {"tam": 11.5}),
                                ("• Textos guía y numeración del informe", {"tam": 11.5}),
                                ("Siguientes pasos", {"tam": 14, "negrita": True, "color": AZUL}),
                                ("• Replicar el coordinador", {"tam": 11.5}),
                                ("• bcrypt para contraseñas", {"tam": 11.5}),
                                ("• HTTPS en producción", {"tam": 11.5})], esp=3)

# ------------------------------------------------------------------ 15. Demo y cierre
s = diapositiva(None, barra="der", notas=(
    "Ahora les mostramos RutaSegura funcionando: login y roles, la respuesta en Impacto social, el mapa, una consulta de riesgo, "
    "el registro de un siniestro, el clúster en vivo y las pruebas de seguridad. La guía paso a paso está en docs/GUIA_DEMO.md. "
    "Muchas gracias; quedamos atentas a sus preguntas."))
texto(s, 2.3, 2.5, 19.3, 5.0, "DEMO EN VIVO", tam=40, negrita=True, color=AZUL, ancla=MSO_ANCHOR.BOTTOM)
texto(s, 2.3, 7.8, 19.3, 7.5, [("1. Login y roles   2. Impacto social   3. Mapa de zonas", {"tam": 15}),
                               ("4. Consultar riesgo   5. Registrar siniestro", {"tam": 15}),
                               ("6. Clúster en vivo   7. Seguridad: 403 · CORS · 429", {"tam": 15}),
                               ("http://localhost:3000", {"tam": 15, "negrita": True, "color": AZUL})], esp=8)
caja(s, 2.3, 15.0, 15.7, 1.0, relleno=None, radio=0.5, grosor=0.75)
texto(s, 2.3, 15.0, 15.7, 1.0, "¡Gracias! · Nicole Sihuincha · Ximena Chavarria", tam=10.5, alin=PP_ALIGN.CENTER, ancla=MSO_ANCHOR.MIDDLE)
ilus(s, 10, 22.4, 4.4, 9.7, 10.0)

prs.save(OUT)
print("Presentación generada:", OUT, "·", len(prs.slides), "diapositivas")
