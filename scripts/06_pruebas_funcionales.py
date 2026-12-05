"""Evaluación experimental (TB2): pruebas funcionales, de seguridad y de carga contra el sistema en ejecución.

Requiere el sistema levantado:  docker compose up -d --build
Uso:
  python scripts/06_pruebas_funcionales.py funcional   # 41 casos de prueba → docs/evidencias_tb2/pruebas_funcionales.{csv,md}
  python scripts/06_pruebas_funcionales.py limite      # efectividad del rate limiting (config. por defecto)
  python scripts/06_pruebas_funcionales.py carga       # latencia bajo concurrencia (levantar la API con RATE_RPS alto)
Variables: API (por defecto http://localhost:8080), WEB (http://localhost:3000), JWT_SECRET (para el caso del token expirado).
Solo usa la biblioteca estándar.
"""
import base64
import csv
import hashlib
import hmac
import http.client
import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVID = os.path.join(RAIZ, "docs", "evidencias_tb2")
os.makedirs(EVID, exist_ok=True)


def leer_env():
    """Lee .env (si existe) para conocer el puerto y el secreto JWT locales."""
    v = {}
    p = os.path.join(RAIZ, ".env")
    if os.path.exists(p):
        for linea in open(p, encoding="utf-8"):
            if "=" in linea and not linea.lstrip().startswith("#"):
                k, _, val = linea.strip().partition("=")
                v[k] = val
    return v


ENV = leer_env()
API = os.environ.get("API", f"http://localhost:{ENV.get('API_PORT', '8080')}")
WEB = os.environ.get("WEB", f"http://localhost:{ENV.get('WEB_PORT', '3000')}")
SECRETO = os.environ.get("JWT_SECRET", ENV.get("JWT_SECRET", ""))


def pedir(metodo, ruta, cuerpo=None, token=None, cab=None, base=None, crudo=None):
    url = (base or API) + ruta
    datos = crudo if crudo is not None else (json.dumps(cuerpo).encode() if cuerpo is not None else None)
    h = {"Content-Type": "application/json"} if datos is not None else {}
    if token:
        h["Authorization"] = "Bearer " + token
    h.update(cab or {})
    req = urllib.request.Request(url, data=datos, method=metodo, headers=h)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            cod, hdr, txt = r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        cod, hdr, txt = e.code, e.headers, e.read()
    ms = (time.perf_counter() - t0) * 1000
    try:
        j = json.loads(txt) if txt else None
    except ValueError:
        j = None
    return cod, j, hdr, ms


def b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def token_falso(secreto, sub, rol, exp):
    h = b64(b'{"alg":"HS256","typ":"JWT"}')
    p = b64(json.dumps({"sub": sub, "rol": rol, "exp": exp}).encode())
    f = b64(hmac.new(secreto.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest())
    return f"{h}.{p}.{f}"


# ------------------------------------------------------------------ pruebas funcionales
casos = []


def caso(id_, modulo, desc, entrada, esperado, fn):
    try:
        obtenido, ok, ms = fn()
    except Exception as e:  # una excepción es un caso fallido, no detiene la batería
        obtenido, ok, ms = f"excepción: {e}", False, 0
    casos.append({"id": id_, "modulo": modulo, "descripcion": desc, "entrada": entrada, "esperado": esperado,
                  "obtenido": obtenido, "estado": "PASA" if ok else "FALLA", "ms": round(ms, 2)})
    print(f"{'PASA ' if ok else 'FALLA'} {id_} [{modulo}] {desc} → {obtenido}")


def funcional():
    st = {}

    def login(u, c):
        cod, j, _, ms = pedir("POST", "/api/login", {"usuario": u, "clave": c})
        return cod, j, ms

    # --- Sistema y autenticación
    def f():
        cod, j, _, ms = pedir("GET", "/health")
        return f"{cod}, nodos {j['nodos_activos']}/{j['nodos_total']}, pg {j['postgres']}, redis {j['redis']}", cod == 200 and j["nodos_activos"] == 3, ms
    caso("CP-01", "Sistema", "Estado del clúster", "GET /health", "200 y 3/3 nodos activos", f)

    def f():
        cod, j, ms = login("admin", "admin123")
        st["admin"] = j["token"]
        return f"{cod}, rol {j['rol']}, expira {j['expira_en_s']} s", cod == 200 and j["rol"] == "admin", ms
    caso("CP-02", "Autenticación", "Login de administrador", "admin / admin123", "200, JWT con rol admin", f)

    def f():
        cod, j, ms = login("analista", "analista123")
        st["lector"] = j["token"]
        return f"{cod}, rol {j['rol']}", cod == 200 and j["rol"] == "lector", ms
    caso("CP-03", "Autenticación", "Login de lector", "analista / analista123", "200, JWT con rol lector", f)

    def f():
        cod, j, ms = login("admin", "clave-incorrecta")
        return f"{cod}, {j['error']}", cod == 401, ms
    caso("CP-04", "Autenticación", "Contraseña incorrecta", "admin / clave-incorrecta", "401", f)

    def f():
        cod, j, _, ms = pedir("POST", "/api/login", {})
        return f"{cod}, {j['error']}", cod == 400, ms
    caso("CP-05", "Autenticación", "Login sin datos", "{}", "400", f)

    # --- Zonas
    def f():
        pedir("GET", "/api/zonas")
        cod, j, h, ms = pedir("GET", "/api/zonas")
        return f"{cod}, {j['total']} zonas, X-Cache {h.get('X-Cache')}", cod == 200 and j["total"] == 15, ms
    caso("CP-06", "Zonas", "Listar zonas de riesgo", "GET /api/zonas", "200 y 15 zonas", f)

    def f():
        cod, _, h, ms = pedir("GET", "/api/zonas")
        return f"X-Cache {h.get('X-Cache')}", h.get("X-Cache") == "HIT", ms
    caso("CP-07", "Zonas", "Caché Redis en la segunda consulta", "GET /api/zonas (repetido)", "X-Cache: HIT", f)

    def f():
        cod, j, _, ms = pedir("GET", "/api/zonas/1")
        return f"{cod}, {j['distrito']} ({j['pct_fallecidos_nacional']} %)", cod == 200 and j["distrito"] == "SAN MARTIN DE PORRES", ms
    caso("CP-08", "Zonas", "Detalle de la zona más crítica", "GET /api/zonas/1", "San Martín de Porres", f)

    def f():
        cod, j, _, ms = pedir("GET", "/api/zonas/99")
        return f"{cod}", cod == 404, ms
    caso("CP-09", "Zonas", "Zona inexistente", "GET /api/zonas/99", "404", f)

    def f():
        cod, j, _, ms = pedir("GET", "/api/resumen")
        st["total"] = j["siniestros_reales"]
        return (f"{cod}, franja {j['franja_nacional_3h']}, top 5 = {j['pct_fallecidos_top5']} %",
                cod == 200 and j["franja_nacional_3h"] == "18:00-20:59" and j["pct_fallecidos_top5"] > 50, ms)
    caso("CP-10", "Impacto social", "Resumen de zonas y horas críticas", "GET /api/resumen", "franja 18:00-20:59, top 5 > 50 %", f)

    # --- Predicción
    def pred(lat, lon, hora=None):
        b = {"lat": lat, "lon": lon}
        if hora is not None:
            b["hora"] = hora
        return pedir("POST", "/api/predict", b)

    def f():
        cod, j, _, ms = pred(-12.0464, -77.0428, 19)
        st["r19"] = j["riesgo"]
        return f"{cod}, zona {j['zona_ranking']}, {j['nivel']} ({j['riesgo']})", cod == 200 and j["zona_ranking"] == 1 and j["nivel"] == "ALTO", ms
    caso("CP-11", "Predicción", "Riesgo en Lima a las 19:00", "lat -12.0464, lon -77.0428, hora 19", "zona 1, nivel ALTO", f)

    def f():
        cod, j, _, ms = pred(-12.0464, -77.0428, 3)
        return f"{cod}, riesgo {j['riesgo']} < {st['r19']}", cod == 200 and j["riesgo"] < st["r19"], ms
    caso("CP-12", "Predicción", "La hora cambia el riesgo", "mismo punto, hora 3", "riesgo menor que a las 19:00", f)

    def f():
        cod, j, _, ms = pred(-13.5319, -71.9675, 18)
        return f"{cod}, {j['zona']}, {j['nivel']}", cod == 200 and "ANTA" in j["zona"], ms
    caso("CP-13", "Predicción", "Punto en Cusco", "lat -13.5319, lon -71.9675", "zona Anta (Cusco)", f)

    def f():
        cod, j, _, ms = pred(-15.5, -70.1333, 19)
        return f"{cod}, {j['zona']}, {j['nivel']}", cod == 200 and "JULIACA" in j["zona"], ms
    caso("CP-14", "Predicción", "Punto en Juliaca", "lat -15.5, lon -70.1333", "zona Juliaca (Puno)", f)

    def f():
        cod, j, _, ms = pred(40.4, -3.7, 10)
        return f"{cod}, {j['error']}", cod == 400, ms
    caso("CP-15", "Predicción", "Coordenadas fuera del Perú", "Madrid (40.4, -3.7)", "400", f)

    def f():
        cod, j, _, ms = pred(-12, -77, 25)
        return f"{cod}, {j['error']}", cod == 400, ms
    caso("CP-16", "Predicción", "Hora inválida", "hora 25", "400", f)

    def f():
        cod, j, _, ms = pedir("POST", "/api/predict", {"lon": -77})
        return f"{cod}", cod == 400, ms
    caso("CP-17", "Predicción", "Falta la latitud", '{"lon": -77}', "400", f)

    # --- Siniestros (PostgreSQL)
    nuevo = {"lat": -12.07, "lon": -77.05, "hora": 19, "fallecidos": 1, "departamento": "lima"}

    def f():
        cod, j, _, ms = pedir("GET", "/api/siniestros?departamento=LIMA&limit=3")
        st["lima"] = j["total"]
        return f"{cod}, {j['devueltos']} de {j['total']}", cod == 200 and j["devueltos"] == 3, ms
    caso("CP-18", "Siniestros", "Consultar siniestros de Lima", "GET ?departamento=LIMA&limit=3", "200 y 3 registros", f)

    def f():
        cod, j, _, ms = pedir("POST", "/api/siniestros", nuevo)
        return f"{cod}", cod == 401, ms
    caso("CP-19", "Seguridad", "Registrar sin token", "POST /api/siniestros", "401", f)

    def f():
        cod, j, _, ms = pedir("POST", "/api/siniestros", nuevo, st["lector"])
        return f"{cod}, {j['error']}", cod == 403, ms
    caso("CP-20", "Seguridad", "Lector intenta registrar", "token de lector", "403", f)

    def f():
        cod, j, _, ms = pedir("POST", "/api/siniestros", nuevo, st["admin"])
        st["id"] = j["id"]
        return f"{cod}, id {j['id']}, zona {j['zona_ranking_asignada']}", cod == 201 and j["zona_ranking_asignada"] == 1, ms
    caso("CP-21", "Siniestros", "Administrador registra un siniestro", "Lima, 19 h, 1 fallecido", "201 y zona 1 asignada", f)

    def f():
        cod, j, _, ms = pedir("GET", "/api/siniestros?departamento=LIMA&limit=1")
        return f"{st['lima']} → {j['total']}, primer id {j['items'][0]['id']}", j["total"] == st["lima"] + 1 and j["items"][0]["id"] == st["id"], ms
    caso("CP-22", "Siniestros", "El registro aparece en la consulta", "GET ?departamento=LIMA", "total +1", f)

    def f():
        cod, j, _, ms = pedir("POST", "/api/siniestros", {**nuevo, "lat": 40.4, "lon": -3.7}, st["admin"])
        return f"{cod}, {j['error']}", cod == 400, ms
    caso("CP-23", "Validación", "Registrar fuera del Perú", "lat 40.4, lon -3.7", "400", f)

    def f():
        cod, j, _, ms = pedir("POST", "/api/siniestros", {**nuevo, "fallecidos": 999}, st["admin"])
        return f"{cod}, {j['error']}", cod == 400, ms
    caso("CP-24", "Validación", "Fallecidos imposibles", "fallecidos 999", "400", f)

    def f():
        cod, j, _, ms = pedir("DELETE", f"/api/siniestros/{st['id']}", token=st["lector"])
        return f"{cod}", cod == 403, ms
    caso("CP-25", "Seguridad", "Lector intenta eliminar", "DELETE con token de lector", "403", f)

    def f():
        cod, j, _, ms = pedir("DELETE", f"/api/siniestros/{st['id']}", token=st["admin"])
        return f"{cod}, eliminado {j['eliminado']}", cod == 200, ms
    caso("CP-26", "Siniestros", "Administrador elimina el registro", f"DELETE /api/siniestros/{{id}}", "200", f)

    def f():
        cod, j, _, ms = pedir("DELETE", f"/api/siniestros/{st['id']}", token=st["admin"])
        return f"{cod}", cod == 404, ms
    caso("CP-27", "Siniestros", "Eliminar un registro que ya no existe", "mismo id", "404", f)

    def f():
        cod, j, _, ms = pedir("DELETE", "/api/siniestros/abc", token=st["admin"])
        return f"{cod}, {j['error']}", cod == 400, ms
    caso("CP-28", "Validación", "Id no numérico", "DELETE /api/siniestros/abc", "400", f)

    # --- Clúster ML
    def f():
        cod, j, _, ms = pedir("POST", "/api/entrenar", {"k": 15}, st["lector"])
        return f"{cod}", cod == 403, ms
    caso("CP-29", "Seguridad", "Lector intenta entrenar", "POST /api/entrenar", "403", f)

    def f():
        cod, j, _, ms = pedir("POST", "/api/entrenar", {"k": 15, "max_iter": 50}, st["admin"])
        return (f"{cod}, {j['nodos']} nodos, {j['iteraciones']} iter, convergió {j['convergio']}, {j['duracion_ms']:.1f} ms",
                cod == 200 and j["nodos"] == 3 and j["convergio"], ms)
    caso("CP-30", "Clúster ML", "Entrenamiento K-Means distribuido", "k 15, max_iter 50", "200, 3 nodos, converge", f)

    def f():
        cod, j, _, ms = pedir("GET", "/api/entrenamientos", token=st["lector"])
        return f"{cod}, {len(j)} entrenamientos", cod == 200 and len(j) >= 1, ms
    caso("CP-31", "Clúster ML", "Lector consulta el historial", "GET /api/entrenamientos", "200", f)

    def f():
        cod, j, _, ms = pedir("GET", "/api/admin/metricas", token=st["admin"])
        return f"{cod}, {j['peticiones']} peticiones, {j['goroutines']} goroutines", cod == 200, ms
    caso("CP-32", "Clúster ML", "Métricas del coordinador", "GET /api/admin/metricas", "200", f)

    # --- Políticas de seguridad
    def f():
        cod, _, h, ms = pedir("OPTIONS", "/api/siniestros", cab={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST"})
        return f"{cod}, ACAO {h.get('Access-Control-Allow-Origin')}", cod == 204 and h.get("Access-Control-Allow-Origin") == "http://localhost:3000", ms
    caso("CP-33", "Seguridad", "CORS: origen permitido", "Origin http://localhost:3000", "204 con Allow-Origin", f)

    def f():
        cod, _, h, ms = pedir("OPTIONS", "/api/siniestros", cab={"Origin": "http://sitio-malicioso.com", "Access-Control-Request-Method": "POST"})
        return f"{cod}, ACAO {h.get('Access-Control-Allow-Origin')}", cod == 403 and not h.get("Access-Control-Allow-Origin"), ms
    caso("CP-34", "Seguridad", "CORS: origen no permitido", "Origin http://sitio-malicioso.com", "403 sin Allow-Origin", f)

    def f():
        u = urlparse(API)
        c = http.client.HTTPConnection(u.hostname, u.port, timeout=10)
        t0 = time.perf_counter()
        c.request("GET", "/ws/metricas?token=" + st["lector"], headers={"Connection": "Upgrade", "Upgrade": "websocket", "Sec-WebSocket-Version": "13",
                                                                        "Sec-WebSocket-Key": "dGhlIHNhbXBsZSBub25jZQ==", "Origin": "http://sitio-malicioso.com"})
        cod = c.getresponse().status
        return f"{cod}", cod == 403, (time.perf_counter() - t0) * 1000
    caso("CP-35", "Seguridad", "WebSocket desde origen ajeno", "Origin http://sitio-malicioso.com", "403", f)

    def f():
        cod, _, h, ms = pedir("GET", "/api/zonas")
        v = {k: h.get(k) for k in ("X-Content-Type-Options", "X-Frame-Options", "Cache-Control")}
        return ", ".join(f"{k}: {x}" for k, x in v.items()), v == {"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Cache-Control": "no-store"}, ms
    caso("CP-36", "Seguridad", "Cabeceras de seguridad", "GET /api/zonas", "nosniff, DENY, no-store", f)

    def f():
        grande = json.dumps({**nuevo, "departamento": "A" * (70 << 10)}).encode()
        cod, j, _, ms = pedir("POST", "/api/siniestros", token=st["admin"], crudo=grande)
        return f"{cod}", cod == 400, ms
    caso("CP-37", "Seguridad", "Cuerpo mayor a 64 KB", "70 KB", "400", f)

    def f():
        cod, j, _, ms = pedir("POST", "/api/entrenar", {"k": 15}, token_falso("secreto-adivinado", "admin", "admin", int(time.time()) + 600))
        return f"{cod}", cod == 401, ms
    caso("CP-38", "Seguridad", "Token con firma falsificada", "JWT firmado con otro secreto", "401", f)

    def f():
        if not SECRETO:
            return "sin JWT_SECRET local: no se puede firmar", False, 0
        cod, j, _, ms = pedir("GET", "/api/entrenamientos", token=token_falso(SECRETO, "admin", "admin", int(time.time()) - 60))
        return f"{cod}", cod == 401, ms
    caso("CP-39", "Seguridad", "Token expirado", "JWT válido con exp vencido", "401", f)

    def f():
        cod, _, h, ms = pedir("GET", "/", base=WEB)
        csp = h.get("Content-Security-Policy", "")
        return f"{cod}, CSP {'presente' if csp else 'ausente'}", cod == 200 and "default-src 'self'" in csp, ms
    caso("CP-40", "Frontend", "La SPA se sirve con CSP", "GET http://localhost:3000/", "200 y Content-Security-Policy", f)

    def f():
        codigos = [pedir("POST", "/api/login", {"usuario": "admin", "clave": f"x{i}"})[0] for i in range(6)]
        cod, j, h, ms = pedir("POST", "/api/login", {"usuario": "admin", "clave": "admin123"})
        return f"{codigos} → {cod}, Retry-After {h.get('Retry-After')} s", cod == 429 and h.get("Retry-After"), ms
    caso("CP-41", "Seguridad", "Fuerza bruta en el login", "6 claves erróneas y luego la correcta", "429 aun con la clave correcta", f)

    # --- salida
    campos = ["id", "modulo", "descripcion", "entrada", "esperado", "obtenido", "estado", "ms"]
    with open(os.path.join(EVID, "pruebas_funcionales.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, campos)
        w.writeheader()
        w.writerows(casos)
    ok = sum(c["estado"] == "PASA" for c in casos)
    md = [f"# Pruebas funcionales y de seguridad\n", f"Ejecutadas el {time.strftime('%Y-%m-%d %H:%M')} contra `{API}` · **{ok}/{len(casos)} casos pasan**.\n",
          "| ID | Módulo | Caso | Esperado | Obtenido | Estado | ms |", "|---|---|---|---|---|---|---:|"]
    md += [f"| {c['id']} | {c['modulo']} | {c['descripcion']} | {c['esperado']} | {c['obtenido']} | {c['estado']} | {c['ms']} |" for c in casos]
    open(os.path.join(EVID, "pruebas_funcionales.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"\n{ok}/{len(casos)} casos pasan")
    return ok == len(casos)


# ------------------------------------------------------------------ rate limiting
def limite(n=200):
    """Envía n peticiones lo más rápido posible desde un solo cliente con la configuración por defecto."""
    t0 = time.perf_counter()
    cods = [pedir("POST", "/api/predict", {"lat": -12.05, "lon": -77.04, "hora": 19})[0] for _ in range(n)]
    seg = time.perf_counter() - t0
    r = {"peticiones": n, "segundos": round(seg, 2), "tasa_enviada_rps": round(n / seg, 1),
         "aceptadas_200": cods.count(200), "rechazadas_429": cods.count(429), "otras": n - cods.count(200) - cods.count(429)}
    r["tasa_aceptada_rps"] = round(r["aceptadas_200"] / seg, 1)
    json.dump(r, open(os.path.join(EVID, "prueba_rate_limit.json"), "w"), indent=2)
    print(json.dumps(r, indent=2))


# ------------------------------------------------------------------ carga
def carga(total=3000):
    """Latencia de /api/predict bajo 1, 10 y 50 clientes concurrentes (API levantada con RATE_RPS alto)."""
    import random
    random.seed(1)
    pts = [(random.uniform(-18, -4), random.uniform(-80.5, -69.5), random.randint(0, 23)) for _ in range(total)]
    out = []
    for hilos in (1, 10, 50):
        def una(p):
            cod, _, _, ms = pedir("POST", "/api/predict", {"lat": p[0], "lon": p[1], "hora": p[2]})
            return cod, ms
        t0 = time.perf_counter()
        with ThreadPoolExecutor(hilos) as ex:
            res = list(ex.map(una, pts))
        seg = time.perf_counter() - t0
        lat = sorted(ms for _, ms in res)
        q = lambda p: round(lat[min(len(lat) - 1, int(p * len(lat)))], 2)
        fila = {"clientes": hilos, "peticiones": total, "ok": sum(c == 200 for c, _ in res), "throughput_rps": round(total / seg, 1),
                "p50_ms": q(.50), "p95_ms": q(.95), "p99_ms": q(.99), "max_ms": round(lat[-1], 2), "media_ms": round(statistics.mean(lat), 2),
                "pct_bajo_100ms": round(100 * sum(x < 100 for x in lat) / total, 2)}
        out.append(fila)
        print(fila)
    json.dump(out, open(os.path.join(EVID, "prueba_carga.json"), "w"), indent=2)


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "funcional"
    {"funcional": funcional, "limite": limite, "carga": carga}[modo]()
