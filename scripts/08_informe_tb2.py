"""Genera el informe final (TB2) a partir del informe de la PC4.

Conserva todo el contenido de la PC3 y la PC4, aplica las correcciones (mejora continua) y agrega
las secciones del TB2 antes de las Conclusiones: frontend web, integración y seguridad de la API,
evaluación experimental, mejoras continuas y gestión del proyecto. Actualiza resumen, objetivos,
conclusiones, recomendaciones, bibliografía y anexos.

Requisitos: haber ejecutado scripts/06_pruebas_funcionales.py, scripts/07_impacto_social.py y la prueba
E2E (tests/e2e), que dejan sus resultados en docs/evidencias_tb2/.
Uso: python scripts/08_informe_tb2.py
"""
import copy
import csv
import json
import os
import sys

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(RAIZ, "docs")
EVID = os.path.join(DOCS, "evidencias_tb2")
CAPT = os.path.join(EVID, "capturas")
GRAF = os.path.join(DOCS, "graficos")
SRC = os.path.join(DOCS, "1ACC0065_PC4_202610_Informe_U20221a963.docx")
OUT = os.path.join(DOCS, "1ACC0065_TB2_202610_Informe_U20221a963.docx")
FECHA = "Lima, 4 de diciembre de 2026"

# ------------------------------------------------------------------ resultados de la evaluación
imp = json.load(open(os.path.join(EVID, "impacto_social.json"), encoding="utf-8"))
rl = json.load(open(os.path.join(EVID, "prueba_rate_limit.json"), encoding="utf-8"))
carga = json.load(open(os.path.join(EVID, "prueba_carga.json"), encoding="utf-8"))
e2e = json.load(open(os.path.join(CAPT, "e2e_resultados.json"), encoding="utf-8"))
pruebas = list(csv.DictReader(open(os.path.join(EVID, "pruebas_funcionales.csv"), encoding="utf-8-sig")))
n_ok = sum(p["estado"] == "PASA" for p in pruebas)
e2e_ok = sum(r["ok"] for r in e2e)
vt, p1, p2 = imp["validacion_temporal"], imp["P1_donde"], imp["P2_cuando"]


def f1(x):
    return f"{x:.1f}"


# ------------------------------------------------------------------ diagrama de arquitectura TB2
def diagrama(ruta):
    fig, ax = plt.subplots(figsize=(9, 5.2))
    ax.set_xlim(0, 10); ax.set_ylim(0, 7.4); ax.axis("off")

    def caja(x, y, w, h, txt, color):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=color, ec="#333", lw=1.1))
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=8.5)

    def flecha(a, b, txt=None, dx=0.12):
        ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="<->", color="#333", lw=1.3))
        if txt:
            ax.text((a[0] + b[0]) / 2 + dx, (a[1] + b[1]) / 2, txt, fontsize=7.5, color="#333")

    caja(3.3, 6.3, 3.4, 0.9, "Navegador del usuario final\n(PNP · SAMU · municipalidad · admin)", "#eeeeee")
    caja(3.3, 4.7, 3.4, 1.0, "Frontend web RutaSegura · nginx :3000\nSPA (HTML/CSS/JS + Leaflet) · CSP\nproxy /api, /ws, /health", "#e3d7f7")
    caja(3.3, 2.75, 3.4, 1.15, "API coordinadora (Go) :8080\nCORS · rate limit · JWT + roles\nREST · WebSocket · REDUCE", "#cfe3ff")
    for i, x in enumerate((0.3, 3.7, 7.1)):
        caja(x, 0.2, 2.6, 1.0, f"nodo{i + 1} (Go) :9000\nMAP de K-Means\npartición {i + 1}/3", "#d8f0d0")
        flecha((5.0, 2.7), (x + 1.3, 1.25))
    caja(0.2, 3.0, 2.5, 0.9, "PostgreSQL\n127.0.0.1 · zonas, siniestros", "#ffe9b8")
    caja(7.3, 3.0, 2.5, 0.9, "Redis\n127.0.0.1 · caché TTL 60 s", "#f7c9c9")
    flecha((2.75, 3.45), (3.25, 3.35)); flecha((6.75, 3.35), (7.25, 3.45))
    flecha((5.0, 6.25), (5.0, 5.75), "HTTP (mismo origen)")
    flecha((5.0, 4.65), (5.0, 3.95), "HTTP + WS · Bearer JWT · X-Real-IP")
    ax.text(5.15, 1.75, "TCP + gob", fontsize=7.5, color="#333")
    plt.tight_layout()
    plt.savefig(ruta, dpi=170)
    plt.close()


DIAG = os.path.join(GRAF, "tb2_arquitectura.png")
diagrama(DIAG)

# ------------------------------------------------------------------ plantillas y utilidades
d = docx.Document(SRC)
P = d.paragraphs


def buscar(texto, desde=0):
    for i in range(desde, len(P)):
        if P[i].text.strip() == texto:
            return i
    raise ValueError(f"no se encontró el párrafo: {texto}")


I_CONC = buscar("4. Conclusiones")
T = {k: copy.deepcopy(P[i]._p) for k, i in {
    "h2": buscar("3.11. Mejoras continuas respecto de la PC3"), "h3": buscar("3.10.1. Datos de prueba"),
    "body": buscar("3.10.1. Datos de prueba") + 1, "bullet": buscar("5. Recomendaciones") + 1,
    "code": buscar("defer c.Close()"), "cap": buscar("Tabla 15"), "captitle": buscar("Componentes del clúster"),
    "note": buscar("Tabla 15") + 2, "empty": buscar("Tabla 15") - 1, "img": buscar("Figura 4") - 1,
}.items()}
TPL = {2: d.tables[20], 3: d.tables[16], 4: d.tables[0], 7: d.tables[8], 8: d.tables[12]}
cont = {"tabla": 22, "figura": 13}


# anchos de columna por defecto (cm) según el número de columnas; el ancho útil de la página es 15.9 cm
ANCHOS = {2: [5.5, 10.4], 3: [4.5, 5.0, 6.4], 4: [3.3, 4.0, 5.6, 3.0], 7: [1.9, 2.0, 2.5, 2.0, 2.0, 2.0, 2.0], 8: [0.7, 3.2, 1.9, 1.1, 1.3, 1.8, 1.8, 4.1]}


def fijar_anchos(tb, cms):
    if not cms:
        return
    tb.autofit = False
    grid = tb._tbl.tblGrid
    for gc, w in zip(grid.findall(qn("w:gridCol")), cms):
        gc.set(qn("w:w"), str(int(w * 567)))
    for fila in tb.rows:
        for c, w in zip(fila.cells, cms):
            c.width = Cm(w)


class Insertor:
    """Inserta elementos antes de un párrafo ancla, copiando el formato de las plantillas."""

    def __init__(self, ancla):
        self.ancla = ancla

    def _nuevo(self, tpl):
        p = copy.deepcopy(tpl)
        self.ancla._p.addprevious(p)
        return docx.text.paragraph.Paragraph(p, self.ancla._parent)

    def clon(self, tpl, texto):
        par = self._nuevo(tpl)
        runs = par.runs
        if runs and texto.startswith("Nota.") and len(runs) >= 2:
            runs[0].text, runs[1].text = "Nota.", texto[5:]
            sobran = runs[2:]
        elif runs:
            runs[0].text = texto
            sobran = runs[1:]
        else:
            par.add_run(texto)
            sobran = []
        for r in sobran:
            r._r.getparent().remove(r._r)
        return par

    def h2(self, t): self.clon(T["h2"], t)
    def h3(self, t): self.clon(T["h3"], t)
    def body(self, t): return self.clon(T["body"], t)
    def vacio(self): self.clon(T["empty"], "")

    def bullet(self, t, negrita=None):
        """Viñeta; si se da `negrita`, ese prefijo va en negrita (como en la sección 3.8.2)."""
        par = self.clon(T["bullet"], t if not negrita else negrita)
        if negrita:
            par.runs[0].bold = True
            par.add_run(t)
        return par

    def pendiente(self, t):
        par = self.body(t)
        for r in par.runs:
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        return par

    def codigo(self, txt):
        for ln in txt.strip("\n").split("\n"):
            self.clon(T["code"], ln)
        self.vacio()

    def tabla(self, titulo, cab, filas, nota="Nota. Elaboración propia.", anchos=None, izquierda=False):
        self.clon(T["cap"], f"Tabla {cont['tabla']}")
        self.clon(T["captitle"], titulo)
        cont["tabla"] += 1
        t = copy.deepcopy(TPL[len(cab)]._tbl)
        self.ancla._p.addprevious(t)
        tb = docx.table.Table(t, self.ancla._parent)
        molde = copy.deepcopy(tb.rows[1]._tr)
        for r in list(tb.rows)[1:]:
            t.remove(r._tr)

        def poner(fila, vals):
            for c, v in zip(fila.cells, vals):
                pars = c.paragraphs
                if pars[0].runs:
                    pars[0].runs[0].text = str(v)
                    for r in pars[0].runs[1:]:
                        r._r.getparent().remove(r._r)
                else:
                    pars[0].add_run(str(v))
                for extra in pars[1:]:
                    extra._p.getparent().remove(extra._p)

        poner(tb.rows[0], cab)
        for f in filas:
            t.append(copy.deepcopy(molde))
            poner(tb.rows[-1], f)
        fijar_anchos(tb, anchos or ANCHOS.get(len(cab)))
        if izquierda:  # la plantilla de 7 columnas es numérica (alineada a la derecha)
            for fila in tb.rows:
                for c in fila.cells:
                    c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT
        if nota:
            self.clon(T["note"], nota)
        self.vacio()

    def figura(self, titulo, ruta, ancho=15, nota=None):
        p = self.clon(T["img"], "")
        for r in list(p.runs):
            r._r.getparent().remove(r._r)
        p.add_run().add_picture(ruta, width=Cm(ancho))
        self.clon(T["cap"], f"Figura {cont['figura']}")
        self.clon(T["captitle"], titulo)
        cont["figura"] += 1
        if nota:
            self.clon(T["note"], nota)
        self.vacio()


def reemplazar(par, texto):
    runs = par.runs
    if texto.startswith("Nota.") and len(runs) >= 2:
        runs[0].text, runs[1].text = "Nota.", texto[5:]
        runs = runs[1:]
    else:
        runs[0].text = texto
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def clonar_despues(par, texto):
    nuevo = copy.deepcopy(par._p)
    par._p.addnext(nuevo)
    np_ = docx.text.paragraph.Paragraph(nuevo, par._parent)
    reemplazar(np_, texto)
    return np_


def borrar(par):
    par._p.getparent().remove(par._p)


# ================================================================== 1. portada, resumen, objetivos
reemplazar(P[buscar("Entregable: PC4")], "Entregable: TB2 (trabajo final)")
reemplazar(P[buscar("Lima, 21 de noviembre de 2026")], FECHA)

i_res = buscar("Palabras clave: K-Means paralelo, Go, goroutines, MapReduce, siniestros de tránsito, data augmentation.")
clonar_despues(P[i_res - 1], (
    "En el trabajo final (TB2) se construyó RutaSegura, un frontend web para usuarios finales (PNP, SAMU y municipalidades) que "
    "consume la API concentradora: muestra el impacto social, un mapa de las 15 zonas, la consulta de riesgo por punto y hora, el "
    "registro de siniestros y el monitoreo en vivo del clúster. La API se protegió con políticas de seguridad: CORS con lista blanca, "
    "autorización por rol, limitación de tasa por IP, verificación de origen en el WebSocket, cabeceras de seguridad y secretos fuera "
    f"del código. La evaluación experimental ejecutó {len(pruebas)} pruebas funcionales y de seguridad ({n_ok} pasan) y {len(e2e)} "
    f"pruebas de extremo a extremo de la interfaz ({e2e_ok} pasan). Con datos reales, {p1['zonas_para_50pct_fallecidos']} de 15 zonas "
    f"concentran la mitad de los fallecidos y la franja más crítica es {p2['franja_nacional']}; además, las cinco zonas críticas "
    f"definidas con 2021-2023 explican el {f1(vt['pct_fallecidos_prueba_en_top5_entrenamiento'])} % de los fallecidos de 2024-2025, "
    "lo que valida su uso para planificar."))
reemplazar(P[buscar("Palabras clave: K-Means paralelo, Go, goroutines, MapReduce, siniestros de tránsito, data augmentation.")],
           "Palabras clave: K-Means paralelo, Go, goroutines, MapReduce, siniestros de tránsito, data augmentation, frontend web, "
           "seguridad de APIs, evaluación experimental.")

i_obj = buscar("Caracterizar cada zona por su franja horaria pico, clase de siniestro y causa principal, para orientar el patrullaje y la ubicación de ambulancias.")
o2 = clonar_despues(P[i_obj], "Evaluar experimentalmente el sistema con datos de prueba, pruebas funcionales y de carga, y responder con evidencia "
                               "la pregunta de impacto social, validando las zonas con datos de un periodo posterior.")
clonar_despues(P[i_obj], "Desarrollar un frontend web orientado al usuario final e integrarlo con la API concentradora bajo políticas de "
                         "seguridad (autenticación, roles, CORS y limitación de tasa).")

# Tabla 1: etapas de la solución
P = d.paragraphs
reemplazar(P[buscar("Etapas de la solución implementadas en el PC3")], "Etapas de la solución (PC3, PC4 y TB2)")
t1 = d.tables[0]
for vals in (["7. Clúster y API (PC4)", "cmd/nodo, cmd/api, internal/red, internal/api", "zonas → API REST/WebSocket, PostgreSQL y Redis", "Go, Docker"],
             ["8. Frontend web (TB2)", "web/public, web/nginx.conf", "API → interfaz para el usuario final", "HTML, CSS, JavaScript, Leaflet, nginx"],
             ["9. Evaluación (TB2)", "scripts/06, scripts/07, tests/e2e", "sistema en ejecución → evidencias", "Python, Node.js (Chrome headless)"]):
    tr = copy.deepcopy(t1.rows[-1]._tr)
    t1._tbl.append(tr)
    for c, v in zip(t1.rows[-1].cells, vals):
        reemplazar(c.paragraphs[0], v)
reemplazar(P[buscar("Tabla 1") + 2], "Nota. Las etapas 7 a 9 se describen en las secciones 3.7 a 3.10 (PC4) y 3.12 a 3.16 (TB2).")

# ================================================================== 2. correcciones de la PC4 (3.10.3)
guias = ["terminal con docker compose ps, 6 contenedores Up", "navegador en http://localhost:8080/swagger",
         "Postman, login con status 200 y el token", "Postman, predict con Status 200 y Time en ms",
         "Postman Runner con las 16 pruebas en verde", "Postman, respuesta con nodos: 3 y convergio: true",
         "Postman o navegador en /health", "psql o DBeaver con los SELECT de la guía"]
borrados = 0
for p in list(d.paragraphs):
    if p.text.strip() in guias:
        borrar(p); borrados += 1
for p in d.paragraphs:
    if p.text.strip() == "Figura 09":
        reemplazar(p, "Figura 9")
P = d.paragraphs

# ================================================================== 3. secciones nuevas del TB2
ins = Insertor(P[buscar("4. Conclusiones")])
cap = lambda n: os.path.join(CAPT, n)

# ---------------- 3.12 Frontend
ins.h2("3.12. Desarrollo del frontend web")
ins.body("Para que el modelo llegue a quienes toman decisiones se construyó RutaSegura, una aplicación web de una sola página (SPA) "
         "que consume la API concentradora. El diseño partió de los usuarios finales y de la pregunta de impacto social: la primera "
         "pantalla después del inicio de sesión responde directamente dónde y cuándo se concentran los fallecidos.")
ins.h3("3.12.1. Usuarios finales y diseño centrado en el usuario")
ins.tabla("Usuarios finales del sistema", ["Usuario", "Necesidad", "Vistas que utiliza"], anchos=[5.0, 5.9, 5.0], filas=[
    ["Analista de tránsito de la PNP / UPIAT", "Decidir dónde y a qué hora patrullar", "Impacto social, Mapa de zonas"],
    ["Coordinador del SAMU o de emergencias regionales", "Ubicar ambulancias cerca de los puntos y horas de mayor riesgo", "Consultar riesgo, Mapa de zonas"],
    ["Técnico municipal de seguridad vial", "Priorizar señalización y control según el tipo de siniestro", "Impacto social (acción sugerida)"],
    ["Administrador del sistema (MTC / ONSV)", "Registrar siniestros, reentrenar el modelo y vigilar el clúster", "Siniestros, Clúster y modelo"],
])
ins.body("Las decisiones de interfaz se tomaron siguiendo las diez heurísticas de usabilidad de Nielsen (2020) y las pautas de "
         "accesibilidad WCAG 2.2 (World Wide Web Consortium [W3C], 2023). La Tabla " + str(cont["tabla"]) + " resume cómo se aplicó cada una.")
ins.tabla("Heurísticas de usabilidad aplicadas", ["Heurística", "Decisión de diseño", "Dónde se ve"], anchos=[4.0, 8.4, 3.5], filas=[
    ["Visibilidad del estado del sistema", "Indicador permanente «Sistema operativo · 3/3 nodos», chip «en vivo» del WebSocket, indicadores de carga y avisos", "Barra superior, Clúster"],
    ["Relación con el mundo real", "Lenguaje del usuario (zonas, franjas, patrullaje) y semáforo de riesgo ALTO / MEDIO / BAJO", "Todas las vistas"],
    ["Control y libertad", "Confirmación antes de eliminar, cierre de sesión y navegación con el botón Atrás (rutas con #)", "Siniestros, menú"],
    ["Consistencia", "El mismo color identifica la prioridad de una zona en el mapa, la lista, los gráficos y las tablas", "Impacto, Mapa"],
    ["Prevención de errores", "Coordenadas tomadas con un clic en el mapa, lista cerrada de departamentos y validación antes de enviar", "Consultar, Siniestros"],
    ["Reconocer antes que recordar", "Ciudades rápidas, botón «Ver en el mapa» y acción sugerida por zona", "Consultar, Impacto"],
    ["Flexibilidad y eficiencia", "Tres formas de elegir un punto (mapa, ciudad, geolocalización) y tira de 24 horas clicable", "Consultar riesgo"],
    ["Diseño minimalista", "Cada vista responde una sola pregunta: indicadores, un gráfico y una tabla", "Impacto social"],
    ["Ayuda para recuperarse de errores", "Mensajes en español con la causa y la acción, por ejemplo «Espera 12 segundos» ante un 429", "Login, formularios"],
    ["Ayuda y documentación", "Usuarios de prueba en el login y enlace a la documentación Swagger", "Login, menú"],
], nota="Nota. Elaboración propia a partir de Nielsen (2020).")
ins.h3("3.12.2. Arquitectura y tecnologías")
ins.body("La SPA se escribió en HTML, CSS y JavaScript sin framework. Así no hay paso de compilación, el frontend pesa menos de "
         "70 KB (sin contar el mapa) y se puede aplicar una política de seguridad de contenido (CSP) estricta. El único componente "
         "externo es Leaflet 1.9.4 (Agafonkin, 2023), que se incluyó en el repositorio para que la demostración funcione sin depender "
         "de un CDN. nginx sirve los archivos estáticos y reenvía /api, /ws, /health y /swagger a la API coordinadora, de modo que el "
         "navegador habla con un solo origen.")
ins.figura("Arquitectura del sistema en el TB2", DIAG, nota="Nota. Elaboración propia. El frontend y la API se ejecutan como contenedores del mismo docker compose.")
ins.tabla("Archivos del frontend", ["Archivo", "Contenido"], anchos=[5.2, 10.7], filas=[
    ["web/public/index.html", "Estructura de las seis vistas (login y cinco secciones) con etiquetas accesibles"],
    ["web/public/js/app.js", "Enrutador por hash, cliente de la API (JWT, 401, 429), mapas, gráficos SVG y WebSocket"],
    ["web/public/css/app.css", "Estilos, semáforo de riesgo y diseño adaptable (escritorio, tableta y móvil)"],
    ["web/public/js/config.js", "Dirección base de la API (vacía = mismo origen mediante nginx)"],
    ["web/nginx.conf", "Proxy hacia la API, WebSocket y cabeceras de seguridad (CSP, X-Frame-Options)"],
    ["web/public/vendor/leaflet", "Biblioteca de mapas Leaflet 1.9.4 incluida localmente"],
])
ins.h3("3.12.3. Vistas del sistema")
ins.tabla("Vistas de RutaSegura", ["Vista", "Qué responde", "Endpoints que consume", "Rol"], anchos=[2.8, 4.6, 5.0, 3.5], filas=[
    ["Inicio de sesión", "¿Quién soy y qué puedo hacer?", "POST /api/login", "Todos"],
    ["Impacto social", "¿En qué zonas y horas se concentran los fallecidos?", "GET /api/resumen", "Todos"],
    ["Mapa de zonas", "¿Dónde está cada zona y cuál es su perfil horario?", "GET /api/zonas, GET /api/zonas/{n}", "Todos"],
    ["Consultar riesgo", "¿Qué tan riesgoso es este punto a esta hora?", "POST /api/predict (24 consultas)", "Todos"],
    ["Siniestros", "Consultar, registrar y eliminar siniestros", "GET, POST /api/siniestros, DELETE /api/siniestros/{id}", "Lectura: todos; escritura: admin"],
    ["Clúster y modelo", "¿Está sano el clúster? Reentrenar K-Means", "GET /health, WS /ws/metricas, POST /api/entrenar, GET /api/entrenamientos", "Monitoreo: todos; entrenar: admin"],
])
ins.figura("Vista Impacto social: indicadores, siniestros por hora y concentración por zona", cap("03_impacto_social.png"))
ins.figura("Vista Mapa de zonas con el detalle de la zona 1 (San Martín de Porres)", cap("05_mapa_zonas.png"))
ins.figura("Vista Consultar riesgo: nivel ALTO en Lima a las 19:00 y riesgo por hora del día", cap("06_consultar_riesgo.png"))
ins.figura("Registro de un siniestro por el administrador (la zona se asigna automáticamente)", cap("07_siniestros_registro.png"))
ins.figura("Monitoreo en vivo del clúster por WebSocket y latencia por endpoint", cap("09_cluster_vivo.png"))
ins.h3("3.12.4. Accesibilidad y diseño adaptable")
for neg, t in [
    ("Teclado y lectores de pantalla. ", "Todos los campos tienen etiqueta, los mensajes de error usan role=\"alert\", los resultados se anuncian con aria-live y el foco es visible."),
    ("Color con apoyo de texto. ", "El nivel de riesgo siempre se muestra con su palabra (ALTO, MEDIO, BAJO) además del color, para personas con daltonismo."),
    ("Diseño adaptable. ", f"En pantallas de menos de 760 px el menú se vuelve desplegable y las tarjetas se apilan (Figura {cont['figura']})."),
    ("Movimiento reducido. ", "Si el sistema operativo pide reducir el movimiento, se desactivan las animaciones."),
]:
    ins.bullet(t, negrita=neg)
ins.figura("Vista Impacto social en un teléfono (390 px de ancho) con el rol lector", cap("11_movil_impacto.png"), ancho=6)

# ---------------- 3.13 Integración y seguridad
ins.h2("3.13. Integración con la API concentradora y políticas de seguridad")
ins.h3("3.13.1. Integración del frontend con la API")
for neg, t in [
    ("Autenticación. ", "El login devuelve un JWT firmado con HS256 que incluye el usuario, el rol y la expiración (2 h). El frontend lo guarda en sessionStorage, que se borra al cerrar la pestaña, y lo envía en la cabecera Authorization: Bearer."),
    ("Manejo de respuestas. ", "Un 401 cierra la sesión y lleva al login; un 403 explica que el rol no tiene permiso; un 429 muestra cuántos segundos esperar (cabecera Retry-After)."),
    ("Tiempo real. ", "La vista del clúster abre un WebSocket (/ws/metricas?token=…) que recibe las métricas cada segundo y se reconecta solo si se corta; la barra superior consulta /health cada 15 s."),
    ("Roles en la interfaz. ", "El rol lector no ve los formularios de registro ni de entrenamiento. Esto es solo comodidad: la autorización real la hace la API."),
    ("Contenido seguro. ", "Todo texto que llega de la API se inserta con textContent y nunca con innerHTML, lo que evita la inyección de scripts (XSS)."),
]:
    ins.bullet(t, negrita=neg)
ins.h3("3.13.2. Políticas de seguridad de la API")
ins.body("Las políticas se eligieron frente a los riesgos del OWASP API Security Top 10 (OWASP Foundation, 2023). Cada una se comprobó "
         "con pruebas automáticas (sección 3.14).")
ins.tabla("Políticas de seguridad configuradas", ["Política", "Riesgo que mitiga", "Implementación", "Verificación"], anchos=[3.0, 3.6, 6.4, 2.9], filas=[
    ["Autorización por rol", "API5:2023 autorización a nivel de función", "Solo admin registra, elimina y entrena; el lector recibe 403", "CP-20, CP-25, CP-29"],
    ["Autenticación JWT", "API2:2023 autenticación débil", "HS256, expiración de 2 h, firma comparada en tiempo constante", "CP-38, CP-39"],
    ["Límite de intentos de login", "Fuerza bruta de contraseñas", "5 intentos por minuto por IP; luego 429 con Retry-After", "CP-41"],
    ["Limitación de tasa por IP", "API4:2023 consumo de recursos sin límite", "Token bucket: 20 peticiones/s con ráfaga de 60 por IP", "Experimento E1"],
    ["Límites de tamaño y tiempo", "API4:2023 consumo de recursos sin límite", "Cuerpo máximo de 64 KB, ReadHeaderTimeout de 5 s, límite de 200 filas por consulta", "CP-37"],
    ["CORS con lista blanca", "API8:2023 mala configuración de seguridad", "ALLOWED_ORIGINS; un preflight de otro origen recibe 403", "CP-33, CP-34"],
    ["Origen del WebSocket", "Secuestro de WebSocket entre sitios (CSWSH)", "Solo se acepta el mismo host o un origen de la lista blanca", "CP-35"],
    ["Cabeceras de seguridad", "API8:2023 mala configuración de seguridad", "nosniff, X-Frame-Options DENY, Referrer-Policy, Cache-Control no-store; CSP en el frontend", "CP-36, CP-40"],
    ["Validación de entradas", "Datos corruptos e inyección", "Coordenadas dentro del Perú, hora 0-23, fallecidos 1-50, departamento de una lista e id numérico; consultas SQL parametrizadas", "CP-15 a CP-17, CP-23, CP-24, CP-28"],
    ["Errores sin detalles internos", "Exposición de información", "Los errores 500 devuelven un mensaje genérico; el detalle solo va al log", "Revisión de código"],
    ["Secretos fuera del código", "API8:2023 mala configuración de seguridad", "JWT_SECRET y la clave de Postgres en .env (no se sube a GitHub); PostgreSQL y Redis solo en 127.0.0.1", "docker compose config"],
    ["Registro de eventos", "Falta de trazabilidad", "Se registran los logins fallidos, los accesos denegados por rol y los bloqueos por tasa", "Logs de la API"],
], nota="Nota. Elaboración propia. Los códigos API2, API4, API5 y API8 corresponden al OWASP API Security Top 10 2023.")
ins.h3("3.13.3. Funcionamiento en Go")
ins.body("Las políticas viven en internal/api/seguridad.go y se aplican en el middleware antes de llegar a cada ruta. La limitación de "
         "tasa usa un token bucket por IP: cada cubeta se rellena a 20 fichas por segundo hasta 60, y cada petición consume una. Un "
         "mutex protege el mapa de cubetas, que es el único estado compartido entre las goroutines que atienden peticiones.")
ins.codigo('''// internal/api/seguridad.go - token bucket por IP
func (l *limitador) permitir(clave string) (bool, int, int) {
    l.mu.Lock()
    defer l.mu.Unlock()
    c, ok := l.cubetas[clave]
    if !ok { c = &cubeta{fichas: l.rafaga, ultima: time.Now()}; l.cubetas[clave] = c }
    c.fichas = math.Min(l.rafaga, c.fichas+time.Since(c.ultima).Seconds()*l.tasa)
    c.ultima = time.Now()
    if c.fichas < 1 { return false, 0, int(math.Ceil((1 - c.fichas) / l.tasa)) } // 429 + Retry-After
    c.fichas--
    return true, int(c.fichas), 0
}''')
ins.body("La autorización por rol envuelve cada ruta de escritura. El rol viaja firmado dentro del JWT, así que el cliente no puede "
         "cambiarlo sin invalidar la firma:")
ins.codigo('''m.HandleFunc("POST /api/siniestros", s.admin(s.crearSiniestro))       // solo admin
m.HandleFunc("GET /api/entrenamientos", s.auth(s.entrenamientos))     // cualquier rol autenticado

func (s *Servidor) conRol(rol string, h http.HandlerFunc) http.HandlerFunc {
    return func(w http.ResponseWriter, r *http.Request) {
        c, err := ValidarClaims(s.Secret, strings.TrimPrefix(r.Header.Get("Authorization"), "Bearer "))
        if err != nil { errj(w, 401, "se requiere JWT válido"); return }
        if rol != "" && c.Rol != rol { errj(w, 403, "su rol no tiene permiso"); return }
        h(w, r)
    }
}''')
ins.h3("3.13.4. Configuración")
ins.tabla("Variables de entorno de seguridad (.env)", ["Variable", "Valor por defecto", "Propósito"], anchos=[5.0, 4.4, 6.5], filas=[
    ["JWT_SECRET", "aleatorio al arrancar", "Secreto para firmar los JWT (mínimo 32 caracteres)"],
    ["POSTGRES_PASSWORD", "siniestros", "Contraseña de PostgreSQL"],
    ["ALLOWED_ORIGINS", "http://localhost:3000, http://127.0.0.1:3000", "Lista blanca de CORS y WebSocket"],
    ["RATE_RPS / RATE_BURST", "20 / 60", "Peticiones por segundo y ráfaga máxima por IP"],
    ["TRUST_PROXY", "1 (en Docker)", "Tomar la IP real del cliente desde X-Real-IP (solo detrás de nginx)"],
    ["API_PORT, WEB_PORT, PG_PORT, REDIS_PORT", "8080, 3000, 5432, 6379", "Puertos publicados en el equipo anfitrión"],
], nota="Nota. Elaboración propia. El archivo .env.example del repositorio documenta cada variable; .env está en .gitignore.")

# ---------------- 3.14 Evaluación experimental
ins.h2("3.14. Evaluación experimental")
ins.body("La evaluación respondió tres preguntas: ¿el sistema hace lo que debe (pruebas funcionales y de interfaz)?, ¿resiste carga y "
         "abuso (experimentos de rendimiento y de limitación de tasa)? y ¿responde la pregunta de impacto social con evidencia que se "
         "sostiene en el tiempo (validación temporal)? Todas las pruebas se ejecutaron contra el sistema completo levantado con "
         "docker compose y se pueden repetir con los scripts del repositorio.")
ins.h3("3.14.1. Datos de prueba")
ins.tabla("Conjuntos de datos de prueba", ["Conjunto", "Origen", "Tamaño", "Uso"], anchos=[3.6, 5.6, 3.0, 3.7], filas=[
    ["Siniestros reales", "ONSV-MTC 2021-2025 (siniestros_base.csv)", f"{imp['datos']['siniestros_reales']:,} siniestros", "Impacto social y validación temporal"],
    ["Siniestros reales en PostgreSQL", "kmeans_puntos_reales.csv", "8,791 siniestros", "API, frontend y /api/resumen"],
    ["Entrenamiento / prueba temporal", "2021-2023 / 2024-2025", "6,872 / 2,233 siniestros", "Validación de zonas y franjas"],
    ["Puntos de consulta fijos", "Ciudades y tramos (Lima, Cusco, Juliaca, etc.)", "17 puntos", "CP-11 a CP-14 y la interfaz"],
    ["Puntos aleatorios en el Perú", "Semilla 1; lat −18 a −4; lon −80.5 a −69.5; hora 0-23", "3,000 consultas", "Experimento de carga"],
    ["Entradas inválidas y ataques", "Madrid, hora 25, 999 fallecidos, id «abc», 70 KB, tokens falsos o vencidos, orígenes ajenos", "15 casos", "Validación y seguridad"],
    ["Usuarios", "admin (rol admin) y analista (rol lector)", "2", "Autorización por rol"],
])
ins.h3("3.14.2. Pruebas funcionales y de seguridad de la API")
modulos = {}
for p in pruebas:
    m = modulos.setdefault(p["modulo"], [0, 0, []])
    m[0] += 1; m[1] += p["estado"] == "PASA"; m[2].append(p["id"])
ins.body(f"El script scripts/06_pruebas_funcionales.py ejecuta {len(pruebas)} casos contra la API en funcionamiento y compara el "
         f"resultado esperado con el obtenido. Pasaron {n_ok} de {len(pruebas)}. La Tabla {cont['tabla']} resume los casos por módulo; el detalle de "
         "cada caso, con la entrada, el resultado obtenido y el tiempo, está en el Anexo E.")
ins.tabla("Resultado de las pruebas funcionales por módulo", ["Módulo", "Casos", "Pasan", "Casos de prueba"], anchos=[4.5, 2.0, 2.0, 7.4], filas=
          [[k, v[0], v[1], f"{v[2][0]} … {v[2][-1]}" if len(v[2]) > 2 else ", ".join(v[2])] for k, v in modulos.items()] +
          [["Total", len(pruebas), n_ok, ""]],
          nota="Nota. Elaboración propia. Ejecución del script scripts/06_pruebas_funcionales.py.")
ins.body("Las pruebas encontraron un defecto real de la PC4: un usuario con rol lector podía registrar y eliminar siniestros y entrenar el "
         "modelo, porque la API solo verificaba que el token fuera válido. Se corrigió con la autorización por rol (sección 3.13.2) y "
         "ahora esos intentos reciben 403. Además, el paquete internal/api tiene 9 pruebas unitarias de seguridad (seguridad_test.go) que "
         "se ejecutan sin base de datos con go test.")
ins.h3("3.14.3. Pruebas de extremo a extremo de la interfaz")
ins.body(f"La prueba tests/e2e/e2e.js controla un navegador Chrome sin ventana (puppeteer-core) que recorre la aplicación como lo haría "
         f"un usuario: inicia sesión con una clave errónea y luego correcta, navega por las cinco vistas, registra y elimina un siniestro, "
         f"entrena el modelo y vuelve a entrar como lector. También verifica que la consola no tenga errores de JavaScript ni bloqueos de "
         f"la CSP. Pasaron {e2e_ok} de {len(e2e)} casos.")
ins.tabla("Casos de la prueba de extremo a extremo", ["Caso", "Resultado"], anchos=[13.0, 2.9], filas=[[r["caso"], "PASA" if r["ok"] else "FALLA"] for r in e2e],
          nota="Nota. Elaboración propia. Las capturas de cada paso están en docs/evidencias_tb2/capturas.")
ins.figura("Prueba E2E: el lector no ve el formulario de registro y recibe un aviso", cap("10_lector_siniestros.png"))
ins.h3("3.14.4. Experimento E1: efectividad de la limitación de tasa")
ins.body(f"Un solo cliente envió {rl['peticiones']} predicciones lo más rápido posible ({f1(rl['tasa_enviada_rps'])} por segundo) con "
         f"la configuración por defecto (20 por segundo y ráfaga de 60). Según el modelo del token bucket deberían aceptarse "
         f"60 + 20 × {rl['segundos']} s ≈ {60 + 20 * rl['segundos']:.0f} peticiones. Se aceptaron {rl['aceptadas_200']} y se rechazaron "
         f"{rl['rechazadas_429']} con 429, así que el límite se cumple con precisión y protege a la API de un cliente abusivo sin "
         "afectar a los demás (el límite es por IP).")
ins.tabla("Resultado del experimento de limitación de tasa", ["Métrica", "Valor"], anchos=[9.0, 6.9], filas=[
    ["Peticiones enviadas", rl["peticiones"]], ["Duración", f"{rl['segundos']} s"], ["Tasa enviada", f"{f1(rl['tasa_enviada_rps'])} req/s"],
    ["Aceptadas (200)", rl["aceptadas_200"]], ["Rechazadas (429)", rl["rechazadas_429"]],
    ["Aceptadas esperadas (60 + 20 × t)", f"{60 + 20 * rl['segundos']:.0f}"], ["Tasa aceptada", f"{f1(rl['tasa_aceptada_rps'])} req/s"],
])
ins.h3("3.14.5. Experimento E2: latencia bajo concurrencia")
ins.body("Se enviaron 3,000 predicciones con puntos y horas aleatorias usando 1, 10 y 50 clientes simultáneos. Para medir el rendimiento "
         "del sistema y no el del limitador, la API se levantó con el límite de tasa desactivado durante este experimento. La latencia "
         "se midió desde el cliente, por lo que incluye el intérprete de Python y la red virtual de Docker Desktop en Windows; el "
         "cálculo dentro de la API es de aproximadamente 0.1 ms.")
ins.tabla("Latencia de POST /api/predict según la concurrencia", ["Clientes", "Peticiones", "Throughput (req/s)", "p50 (ms)", "p95 (ms)", "p99 (ms)", "% < 100 ms"],
          [[r["clientes"], f"{r['peticiones']:,}", r["throughput_rps"], r["p50_ms"], r["p95_ms"], r["p99_ms"], r["pct_bajo_100ms"]] for r in carga],
          nota="Nota. Elaboración propia. Equipo local con Docker Desktop; todas las peticiones respondieron 200.")
c10 = carga[1]; c50 = carga[2]
ins.body(f"Con hasta 10 clientes el p99 es de {c10['p99_ms']} ms y el sistema atiende unas {int(c10['throughput_rps'])} peticiones por "
         f"segundo, muy por debajo del límite de 100 ms. Con 50 clientes la cola de espera se alarga: el {c50['pct_bajo_100ms']} % de las "
         f"respuestas sigue bajo 100 ms, pero el p95 llega a {c50['p95_ms']} ms. El throughput no crece de 10 a 50 clientes, lo que indica "
         "que el cuello de botella es el equipo de pruebas (cliente y API en la misma máquina) y no el cálculo. Para más usuarios se "
         "recomienda replicar la API detrás de nginx (sección 5).")
ins.h3("3.14.6. Respuesta a la pregunta de impacto social")
ins.body(f"La pregunta fue: {imp['pregunta']} Para responderla se usaron solo los {imp['datos']['siniestros_reales']:,} siniestros "
         f"reales ({imp['datos']['fallecidos']:,} fallecidos), asignando cada uno a la zona del centroide más cercano (script "
         "scripts/07_impacto_social.py).")
fg = cont["figura"]
for neg, t in [
    ("¿Dónde? ", f"{p1['zonas_para_50pct_fallecidos']} de las 15 zonas concentran la mitad de los fallecidos y {p1['zonas_para_80pct_fallecidos']} zonas el 80 %. Solo San Martín de Porres (Lima) reúne el {f1(p1['ranking'][0]['pct'])} % (Figura {fg})."),
    ("¿Cuándo? ", f"La franja más crítica del país es {p2['franja_nacional']} ({f1(p2['pct_siniestros_franja_nacional'])} % de los siniestros en 3 de las 24 horas). Entre las 18:00 y las 05:59 ocurre el {f1(p2['pct_fallecidos_18_a_06h'])} % de los fallecidos (Figura {fg + 1})."),
    ("¿Cuándo en cada zona? ", f"No todas las zonas siguen el patrón nacional: San Martín de Porres y Salas (Ica) tienen su pico al amanecer (05:00 y 04:00), mientras que la mayoría lo tiene al anochecer (Figura {fg + 2}). Por eso el patrullaje debe programarse por zona."),
    ("¿Qué días? ", f"De viernes a domingo ocurre el {f1(p2['pct_fallecidos_vie_a_dom'])} % de los fallecidos, más que el 42.9 % que correspondería a 3 de 7 días (Figura {fg + 3})."),
]:
    ins.bullet(t, negrita=neg)
ins.figura("Porcentaje de fallecidos por zona (las cinco primeras resaltadas)", os.path.join(GRAF, "tb2_pareto_zonas.png"),
           nota="Nota. Elaboración propia con datos reales del ONSV-MTC 2021-2025.")
ins.figura("Siniestros fatales por hora del día", os.path.join(GRAF, "tb2_horas_nacional.png"), nota="Nota. Elaboración propia con datos reales.")
ins.figura("Distribución horaria de los siniestros en las 10 zonas principales", os.path.join(GRAF, "tb2_heatmap_zona_hora.png"),
           nota="Nota. Elaboración propia. Cada fila suma 100 %; el recuadro marca la franja crítica de 3 horas de la zona.")
ins.figura("Fallecidos por día de la semana", os.path.join(GRAF, "tb2_dia_semana.png"), ancho=13, nota="Nota. Elaboración propia con datos reales.")

def accion(z):
    rk = imp["P1_donde"]["ranking"].index(z) + 1
    base = "Patrullaje y ambulancia en espera" if rk <= 5 else "Patrullaje preventivo" if rk <= 10 else "Vigilancia"
    c = z["clase"].upper()
    extra = "control peatonal" if "ATROPELLO" in c else "control de velocidad en curvas" if ("DESPISTE" in c or "VOLCADURA" in c) else "control en intersecciones"
    return f"{base} de {z['franja']}; {extra}"

ins.tabla("Respuesta a la pregunta de impacto social: zonas, franjas y acción sugerida",
          ["#", "Zona", "Fallecidos", "%", "% acum.", "Franja crítica", "Tipo principal", "Acción sugerida"],
          [[i + 1, z["zona"], f"{z['fallecidos']:,}", z["pct"], z["pct_acum"], z["franja"], z["clase"].lower(), accion(z)] for i, z in enumerate(p1["ranking"])],
          nota="Nota. Elaboración propia con 9,105 siniestros reales del ONSV-MTC (2021-2025). La acción sugerida es la misma que muestra la vista Impacto social.")
ins.h3("3.14.7. Validación temporal de las zonas")
ins.body("Para que las zonas sirvan para planificar, deben anticipar dónde ocurrirán los siniestros futuros y no solo describir el pasado. "
         "Por eso se definieron las zonas y franjas críticas solo con 2021-2023 y se midió cuánto explican de los fallecidos de 2024-2025, "
         "datos que no se usaron para definirlas.")
ins.tabla("Validación temporal (definición 2021-2023, prueba 2024-2025)", ["Métrica", "Valor", "Interpretación"], anchos=[6.4, 2.2, 7.3], filas=[
    ["Coincidencias entre las 5 zonas críticas de ambos periodos", f"{vt['coincidencias_top5']} de 5", "El ranking es estable; solo Juliaca sale y entra Cerro Colorado"],
    ["% de fallecidos 2024-2025 en las 5 zonas críticas de 2021-2023", f"{f1(vt['pct_fallecidos_prueba_en_top5_entrenamiento'])} %", "Más de la mitad de las muertes futuras ocurrió donde el modelo indicó"],
    ["Correlación de Spearman entre los rankings de zonas", f"{vt['spearman_ranking_zonas']:.2f}", "Correlación positiva fuerte"],
    ["% de fallecidos 2024-2025 dentro de la franja crítica aprendida para su zona", f"{f1(vt['pct_fallecidos_prueba_en_franja_critica_aprendida'])} %", "Frente al 12.5 % esperado al azar (3 de 24 horas)"],
    ["Mejora de la franja crítica sobre el azar (lift)", f"× {vt['lift_franja']}", "Patrullar en la franja aprendida rinde 1.5 veces más que hacerlo al azar"],
])
ins.figura("Validación temporal: porcentaje de fallecidos por zona en cada periodo", os.path.join(GRAF, "tb2_validacion_temporal.png"),
           nota="Nota. Elaboración propia con datos reales; 2024 y 2025 son preliminares en la fuente.")
ins.body(f"Conclusión del experimento: concentrar el patrullaje y las ambulancias en las cinco zonas críticas, en la franja de cada una, "
         f"habría cubierto el {f1(vt['pct_fallecidos_prueba_en_top5_entrenamiento'])} % de las muertes de los dos años siguientes. Esto "
         "responde la pregunta de impacto social con evidencia que se sostiene fuera de los datos usados para construir el modelo.")
ins.h3("3.14.8. Limitaciones")
for t in [
    "Los datos de 2024 y 2025 son preliminares en la fuente, por lo que las cifras de la validación pueden cambiar.",
    "Las zonas tienen radios de 15 a 103 km: sirven para asignar recursos por región, pero no identifican intersecciones concretas.",
    "El índice de riesgo de /api/predict combina el peso de la zona y su perfil horario; es una priorización relativa, no una probabilidad de accidente.",
    "Las pruebas de carga se hicieron en un solo equipo, con el cliente y el servidor compitiendo por la misma CPU.",
]:
    ins.bullet(t)

# ---------------- 3.15 Mejoras continuas
ins.h2("3.15. Mejoras continuas respecto de la PC4")
ins.tabla("Observaciones de la PC4 y su corrección en el TB2", ["Pendiente o error en la PC4", "Cómo se atendió en el TB2"], anchos=[7.4, 8.5], filas=[
    ["Faltaba la interfaz web (SPA)", "Implementada: RutaSegura con seis vistas, servida por nginx (sección 3.12)"],
    ["Un usuario con rol lector podía registrar, eliminar y entrenar (encontrado en las pruebas)", "Autorización por rol: esas operaciones son solo de admin y el lector recibe 403"],
    ["CORS permitía cualquier origen (Access-Control-Allow-Origin: *)", "Lista blanca configurable (ALLOWED_ORIGINS) y preflight rechazado con 403"],
    ["El WebSocket aceptaba conexiones desde cualquier origen", "Se verifica el origen antes de aceptar la conexión"],
    ["No había límite de peticiones ni de intentos de login", "Token bucket por IP y 5 intentos de login por minuto"],
    ["El secreto JWT y la clave de Postgres estaban escritos en docker-compose.yml", "Se leen desde .env, que no se sube; se agregó .env.example"],
    ["PostgreSQL y Redis escuchaban en todas las interfaces de red", "Ahora solo escuchan en 127.0.0.1"],
    ["Los errores 500 devolvían el mensaje interno de PostgreSQL", "Mensaje genérico al cliente y detalle solo en el log"],
    ["Las métricas mostraban rutas duplicadas («POST POST /api/login»)", "Se usa el patrón de ruta de Go 1.22, que ya incluye el método"],
    ["Puertos fijos que chocaban con otros servicios del equipo", "Puertos configurables (API_PORT, WEB_PORT, PG_PORT, REDIS_PORT)"],
    ["La sección 3.10.3 conservaba los textos guía de las capturas y una «Figura 09»", f"Se eliminaron los {borrados} textos guía y se corrigió la numeración"],
    ["Replicar el coordinador para eliminar el punto único de falla", "No se implementó; se mantiene como recomendación"],
    ["Entrenar los nodos con los 1.16 M de registros", "No se implementó: el sistema en línea usa los 8,791 registros reales, que son los que aportan información"],
])

# ---------------- 3.16 Gestión del proyecto
ins.h2("3.16. Gestión del proyecto en el TB2")
ins.body("El TB2 se desarrolló en la rama feature/tb2-frontend siguiendo Git Flow: un commit por paso, integración en develop y paso a "
         "main mediante pull request. Las tareas se registraron en el tablero Kanban del proyecto en GitHub (Anexo B).")
ins.tabla("Commits del TB2", ["Commit", "Descripción"], anchos=[3.0, 12.9], filas=[
    ["b41f1dd", "Limpieza: quitar archivos temporales de Office e ignorar ~$* y .env"],
    ["8ebd43c", "Paso 1: frontend web RutaSegura (SPA + nginx) y endpoint /api/resumen"],
    ["6e1faa8", "Paso 2: políticas de seguridad de la API concentradora"],
    ["760f0f8", "Paso 3: evaluación experimental"],
    ["(este informe)", "Paso 4: informe final del TB2, guía de demostración y bitácora"],
])

# ================================================================== 4. conclusiones y recomendaciones
P = d.paragraphs
ult_conc = P[buscar("5. Recomendaciones") - 1]
for t in reversed([
    "El frontend RutaSegura lleva el modelo al usuario final: la primera pantalla responde la pregunta de impacto social y las demás permiten "
    "explorar las zonas, consultar el riesgo de un punto a cualquier hora, registrar siniestros y vigilar el clúster en tiempo real.",
    "La API concentradora quedó protegida con autorización por rol, CORS con lista blanca, limitación de tasa, verificación de origen del "
    "WebSocket, cabeceras de seguridad y secretos fuera del código. Las pruebas encontraron y permitieron corregir que un lector podía escribir.",
    f"La evaluación experimental confirma el funcionamiento: {n_ok} de {len(pruebas)} pruebas funcionales y {e2e_ok} de {len(e2e)} pruebas de "
    f"interfaz pasan; el limitador acepta exactamente lo que predice el token bucket; y con hasta 10 clientes el p99 es de {c10['p99_ms']} ms.",
    f"La respuesta a la pregunta de impacto social se sostiene en el tiempo: las cinco zonas críticas de 2021-2023 explican el "
    f"{f1(vt['pct_fallecidos_prueba_en_top5_entrenamiento'])} % de los fallecidos de 2024-2025 y la franja crítica de cada zona concentra "
    f"{vt['lift_franja']} veces más muertes que una franja al azar, por lo que el sistema sirve para planificar el patrullaje y las ambulancias.",
]):
    clonar_despues(ult_conc, t)

P = d.paragraphs
i_spa = next(i for i, p in enumerate(P) if p.text.startswith("Para la entrega final, desarrollar la interfaz SPA"))
reemplazar(P[i_spa], "Replicar la API coordinadora detrás de nginx (balanceo de carga) y mover el limitador de tasa a Redis para que el "
                     "límite sea común a todas las réplicas; esto elimina el punto único de falla y sostiene más de 50 clientes simultáneos.")
i_rec = buscar("5. Recomendaciones")
ult_rec = P[buscar("Bibliografía") - 1]
for t in reversed([
    "Guardar las contraseñas con un algoritmo lento y con sal (bcrypt o Argon2) en lugar de SHA-256, y publicar el sistema solo por HTTPS "
    "(TLS en nginx), con lo que el WebSocket pasa a wss://.",
    "Agregar tokens de refresco y revocación de sesiones, y probar la interfaz con usuarios reales de la PNP y del SAMU para medir su "
    "usabilidad (por ejemplo, con la escala SUS).",
    "Repetir la validación temporal cuando el ONSV publique las cifras definitivas de 2024 y 2025, y reentrenar las zonas cada año.",
]):
    clonar_despues(ult_rec, t)

# ================================================================== 5. bibliografía (orden alfabético)
P = d.paragraphs
def ref_antes(texto_siguiente, ref):
    i = next(i for i, p in enumerate(P) if p.text.startswith(texto_siguiente))
    nuevo = copy.deepcopy(P[i]._p)
    P[i]._p.addprevious(nuevo)
    reemplazar(docx.text.paragraph.Paragraph(nuevo, P[i]._parent), ref)

ref_antes("Amdahl, G. M.", "Agafonkin, V. (2023). Leaflet (versión 1.9.4) [Software]. https://leafletjs.com")
ref_antes("Observatorio Nacional de Seguridad Vial", "Nielsen, J. (2020, 15 de noviembre). 10 usability heuristics for user interface design. "
          "Nielsen Norman Group. https://www.nngroup.com/articles/ten-usability-heuristics/")
P = d.paragraphs
i_go = next(i for i, p in enumerate(P) if p.text.startswith("The Go Authors"))
clonar_despues(P[i_go], "World Wide Web Consortium [W3C]. (2023). Web Content Accessibility Guidelines (WCAG) 2.2. https://www.w3.org/TR/WCAG22/")
i_oms = next(i for i, p in enumerate(P) if p.text.startswith("Organización Mundial de la Salud"))
clonar_despues(P[i_oms], "OWASP Foundation. (2023). OWASP API Security Top 10 – 2023. https://owasp.org/API-Security/editions/2023/en/0x11-t10/")

# ================================================================== 6. anexos
P = d.paragraphs
i_video = next(i for i, p in enumerate(P) if p.text.startswith("Video de presentación:"))
clonar_despues(P[i_video], "Evidencias del TB2 (pruebas, capturas y gráficos): carpeta docs/evidencias_tb2 del repositorio.")
clonar_despues(P[i_video], "Frontend web (al ejecutar docker compose up -d --build): http://localhost:3000 · API y Swagger: http://localhost:8080/swagger")

# Anexo B: Kanban
P = d.paragraphs
anexo_b = Insertor(P[buscar("Anexo C. Reporte de participación")])
anexo_b.body("Tarjetas del tablero Kanban del proyecto en GitHub correspondientes al TB2 (columna «Done»):")
anexo_b.tabla("Tarjetas del tablero Kanban para el TB2", ["Tarjeta", "Estado"], anchos=[13.0, 2.9], filas=[
    ["Frontend: login, impacto social, mapa, consulta de riesgo, siniestros y clúster", "Done"],
    ["Endpoint /api/resumen para la pregunta de impacto social", "Done"],
    ["Seguridad: CORS, roles, rate limiting, WebSocket, cabeceras y .env", "Done"],
    ["Pruebas funcionales y de seguridad (41 casos)", "Done"],
    ["Pruebas E2E de la interfaz (19 casos)", "Done"],
    ["Experimentos de carga y de limitación de tasa", "Done"],
    ["Análisis de impacto social y validación temporal", "Done"],
    ["Informe final TB2 y guía de demostración", "Done"],
    ["Presentación y sustentación (semana 15)", "To do"],
], nota="Nota. Elaboración propia.")
anexo_b.pendiente("[Pegar aquí la captura del tablero Kanban actualizado en GitHub y borrar este texto]")
anexo_b.vacio()

# Anexo C: participación (se agrega la fila del TB2 de cada integrante)
P = d.paragraphs
i_tc = buscar("Anexo C. Reporte de participación")
reemplazar(P[i_tc + 1], f"Tabla {cont['tabla']}")
cont["tabla"] += 1
tp = d.tables[-1] if d.tables[-1].rows[0].cells[0].text == "Integrante" else next(t for t in d.tables if t.rows[0].cells[0].text == "Integrante")
for nombre in ("Nicole Sihuincha Schermuly", "Ximena Chavarria Barrios"):
    tr = copy.deepcopy(tp.rows[-1]._tr)
    tp._tbl.append(tr)
    reemplazar(tp.rows[-1].cells[0].paragraphs[0], f"{nombre} (TB2)")
    # participación del TB2 confirmada por el equipo: ambas integrantes por igual
    reemplazar(tp.rows[-1].cells[1].paragraphs[0], "Participación por igual en el TB2: frontend web RutaSegura; políticas de seguridad "
               "de la API; pruebas funcionales, E2E y experimentos de carga y de limitación de tasa; análisis de impacto social y "
               "validación temporal; redacción del informe final; gestión del repositorio y del tablero Kanban")

# Anexo E: detalle de pruebas (al final del documento)
fin = d.add_paragraph()
anexo_e = Insertor(fin)
anexo_e.h2("Anexo E. Detalle de las pruebas funcionales y de seguridad")
anexo_e.tabla("Casos de prueba de la API (scripts/06_pruebas_funcionales.py)",
              ["ID", "Módulo", "Caso", "Entrada", "Esperado", "Obtenido", "Estado"], anchos=[1.4, 1.9, 2.8, 2.8, 2.2, 3.2, 1.6], izquierda=True, filas=
              [[p["id"], p["modulo"], p["descripcion"], p["entrada"], p["esperado"], p["obtenido"], p["estado"]] for p in pruebas],
              nota=f"Nota. Elaboración propia. {n_ok} de {len(pruebas)} casos pasan.")
borrar(fin)

# ================================================================== 7. listas numeradas: cada lista empieza en 1
# (en la PC4 todas compartían el numId 6, por eso las conclusiones empezaban en «10.»)
numbering = d.part.numbering_part.element
ids = [int(n.get(qn("w:numId"))) for n in numbering.findall(qn("w:num"))]
abstract6 = next(n for n in numbering.findall(qn("w:num")) if n.get(qn("w:numId")) == "6").find(qn("w:abstractNumId")).get(qn("w:val"))
previo, primera, reinicios, actual = False, True, 0, 6
for p in d.paragraphs:
    pPr = p._p.pPr
    nid = pPr.numPr.numId if (pPr is not None and pPr.numPr is not None) else None
    es6 = nid is not None and nid.val == 6
    if es6 and not previo:
        if primera:
            primera = False
        else:
            actual = max(ids) + 1
            ids.append(actual)
            num = OxmlElement("w:num"); num.set(qn("w:numId"), str(actual))
            a = OxmlElement("w:abstractNumId"); a.set(qn("w:val"), abstract6); num.append(a)
            ov = OxmlElement("w:lvlOverride"); ov.set(qn("w:ilvl"), "0")
            so = OxmlElement("w:startOverride"); so.set(qn("w:val"), "1"); ov.append(so); num.append(ov)
            numbering.append(num)
            reinicios += 1
    if es6:
        nid.val = actual
    previo = es6
print("listas reiniciadas:", reinicios)

# ================================================================== 8. índice: Word lo actualiza al abrir
upd = OxmlElement("w:updateFields")
upd.set(qn("w:val"), "true")
d.settings.element.append(upd)

d.save(OUT)
print(f"Informe generado: {OUT}")
print(f"tablas hasta {cont['tabla'] - 1}, figuras hasta {cont['figura'] - 1}, textos guía eliminados: {borrados}")
