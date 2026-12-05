/* RutaSegura — SPA sin dependencias (solo Leaflet para mapas).
 * Seguridad en el cliente:
 *  - todo el texto que viene de la API se inserta con textContent (nunca innerHTML) → sin XSS;
 *  - el JWT se guarda en sessionStorage (se borra al cerrar la pestaña) y se cierra la sesión al expirar o ante un 401;
 *  - el rol solo oculta opciones: la autorización real la hace la API (403 si un lector intenta escribir).
 */
"use strict";
(() => {
  const BASE = (window.RS_CONFIG && window.RS_CONFIG.API_BASE) || "";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const fmt = (n, d = 0) => Number(n).toLocaleString("es-PE", { minimumFractionDigits: d, maximumFractionDigits: d });
  const hh = (h) => String(h).padStart(2, "0") + ":00";

  const DEPARTAMENTOS = ["AMAZONAS", "ANCASH", "APURIMAC", "AREQUIPA", "AYACUCHO", "CAJAMARCA", "CALLAO", "CUSCO", "HUANCAVELICA",
    "HUANUCO", "ICA", "JUNIN", "LA LIBERTAD", "LAMBAYEQUE", "LIMA", "LORETO", "MADRE DE DIOS", "MOQUEGUA", "PASCO", "PIURA", "PUNO",
    "SAN MARTIN", "TACNA", "TUMBES", "UCAYALI"];
  const CIUDADES = [
    ["Lima - Cercado", -12.0464, -77.0428], ["Lima - San Martín de Porres", -11.9925, -77.0569], ["Callao", -12.0566, -77.1181],
    ["Panamericana Sur - Cañete", -13.0767, -76.3872], ["Arequipa", -16.409, -71.5375], ["Trujillo", -8.1118, -79.0287],
    ["Chiclayo", -6.7714, -79.8409], ["Piura", -5.1945, -80.6328], ["Cusco", -13.5319, -71.9675], ["Huancayo", -12.0651, -75.2049],
    ["Juliaca", -15.5, -70.1333], ["Puno", -15.8402, -70.0219], ["Ica", -14.0678, -75.7286], ["Tacna", -18.0066, -70.2463],
    ["Cajamarca", -7.1638, -78.5003], ["Iquitos", -3.7437, -73.2516], ["Pucallpa", -8.3791, -74.5539]];
  const COLOR = { alto: "#c62828", medio: "#ef8f00", bajo: "#43a047" };
  const nivelZona = (rk) => (rk <= 5 ? "alto" : rk <= 10 ? "medio" : "bajo");
  const nivelRiesgo = (r) => (r >= 0.66 ? "ALTO" : r >= 0.33 ? "MEDIO" : "BAJO");
  const colorRiesgo = (r) => (r >= 0.66 ? COLOR.alto : r >= 0.33 ? COLOR.medio : COLOR.bajo);

  // ------------------------------------------------------------------ DOM seguro
  function el(tag, attrs = {}, ...hijos) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === "class") e.className = v;
      else if (k === "text") e.textContent = v;
      else if (k === "style") Object.assign(e.style, v);
      else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
      else e.setAttribute(k, v === true ? "" : v);
    }
    for (const h of hijos.flat()) if (h != null && h !== false) e.append(h instanceof Node ? h : String(h));
    return e;
  }
  function svg(tag, attrs = {}, ...hijos) {
    const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    for (const h of hijos) if (h != null) e.append(h instanceof Node ? h : document.createTextNode(String(h)));
    return e;
  }
  const vaciar = (n) => { n.replaceChildren(); return n; };
  const cargando = (n, txt = "Cargando…") => vaciar(n).append(el("div", { class: "cargando", text: txt }));

  function toast(msg, tipo = "") {
    const t = el("div", { class: "toast " + tipo, role: "status", text: msg });
    $("#toasts").append(t);
    setTimeout(() => t.remove(), 4500);
  }
  function confirmar(texto) {
    const d = $("#dlg-confirmar");
    $("#dlg-texto").textContent = texto;
    d.showModal();
    return new Promise((ok) => d.addEventListener("close", () => ok(d.returnValue === "si"), { once: true }));
  }
  function mostrarError(n, msg) { n.textContent = msg; n.hidden = !msg; }

  // ------------------------------------------------------------------ sesión y API
  let ses = null;
  let timerExp = null;
  class ApiError extends Error { constructor(status, msg) { super(msg); this.status = status; } }

  function leerJWT(tok) {
    try { return JSON.parse(atob(tok.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))); } catch { return {}; }
  }
  function guardarSesion(s) { ses = s; sessionStorage.setItem("rs_sesion", JSON.stringify(s)); }
  function cargarSesion() {
    try {
      const s = JSON.parse(sessionStorage.getItem("rs_sesion"));
      if (s && s.exp * 1000 > Date.now()) return s;
    } catch { /* sesión corrupta */ }
    sessionStorage.removeItem("rs_sesion");
    return null;
  }
  function cerrarSesion(msg) {
    ses = null;
    sessionStorage.removeItem("rs_sesion");
    clearTimeout(timerExp);
    detenerVivo();
    clearInterval(timerEstado);
    document.body.classList.remove("rol-admin", "rol-lector");
    $("#vista-app").hidden = true;
    $("#vista-login").hidden = false;
    $("#clave").value = "";
    mostrarError($("#login-error"), msg || "");
    $("#usuario").focus();
  }

  async function api(ruta, { method = "GET", body, auth = true } = {}) {
    const headers = {};
    if (body !== undefined) headers["Content-Type"] = "application/json";
    if (auth && ses) headers.Authorization = "Bearer " + ses.token;
    const t0 = performance.now();
    let res;
    try {
      res = await fetch(BASE + ruta, { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined });
    } catch {
      throw new ApiError(0, "No se pudo conectar con la API. ¿Está levantado el sistema (docker compose up)?");
    }
    const ms = performance.now() - t0;
    const txt = await res.text();
    let data = null;
    try { data = txt ? JSON.parse(txt) : null; } catch { data = { error: txt }; }
    if (res.status === 401 && ses && ruta !== "/api/login") {
      cerrarSesion("Tu sesión expiró o no es válida. Vuelve a ingresar.");
      throw new ApiError(401, "Sesión expirada");
    }
    if (res.status === 429) {
      const s = res.headers.get("Retry-After") || "unos";
      throw new ApiError(429, `Demasiadas solicitudes. Espera ${s} segundos e inténtalo de nuevo.`);
    }
    if (!res.ok) throw new ApiError(res.status, (data && data.error) || `Error ${res.status}`);
    return { data, ms, headers: res.headers };
  }

  // datos compartidos (se piden una vez por sesión)
  const memo = {};
  const obtener = (clave, ruta) => (memo[clave] ||= api(ruta).then((r) => r.data).catch((e) => { delete memo[clave]; throw e; }));
  const zonas = () => obtener("zonas", "/api/zonas").then((d) => d.zonas);
  const resumen = () => obtener("resumen", "/api/resumen");

  // ------------------------------------------------------------------ login
  $("#ver-clave").addEventListener("click", () => {
    const c = $("#clave");
    c.type = c.type === "password" ? "text" : "password";
    $("#ver-clave").setAttribute("aria-label", c.type === "password" ? "Mostrar contraseña" : "Ocultar contraseña");
  });
  $("#form-login").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const usuario = $("#usuario").value.trim(), clave = $("#clave").value;
    if (!usuario || !clave) return mostrarError($("#login-error"), "Ingresa usuario y contraseña.");
    const b = $("#btn-login");
    b.disabled = true; b.textContent = "Ingresando…";
    try {
      const { data } = await api("/api/login", { method: "POST", body: { usuario, clave }, auth: false });
      const p = leerJWT(data.token);
      guardarSesion({ token: data.token, usuario: p.sub || usuario, rol: data.rol || p.rol, exp: p.exp });
      entrar();
    } catch (e) {
      mostrarError($("#login-error"), e.status === 401 ? "Usuario o contraseña incorrectos." : e.message);
    } finally {
      b.disabled = false; b.textContent = "Ingresar";
    }
  });
  $("#btn-salir").addEventListener("click", () => cerrarSesion("Sesión cerrada."));

  function entrar() {
    for (const k of Object.keys(memo)) delete memo[k];
    $("#vista-login").hidden = true;
    $("#vista-app").hidden = false;
    $("#usuario-nombre").textContent = ses.usuario;
    $("#usuario-rol").textContent = ses.rol === "admin" ? "Administrador" : "Lector";
    document.body.classList.toggle("rol-admin", ses.rol === "admin");
    document.body.classList.toggle("rol-lector", ses.rol !== "admin");
    clearTimeout(timerExp);
    timerExp = setTimeout(() => cerrarSesion("Tu sesión expiró (2 h). Vuelve a ingresar."), ses.exp * 1000 - Date.now());
    estadoSistema();
    clearInterval(timerEstado);
    timerEstado = setInterval(estadoSistema, 15000);
    if (!location.hash) location.hash = "#impacto";
    else navegar();
  }

  // ------------------------------------------------------------------ navegación
  const iniciadas = new Set();
  const VISTAS = { impacto: vistaImpacto, mapa: vistaMapa, consultar: vistaConsultar, siniestros: vistaSiniestros, cluster: vistaCluster };
  let vistaActual = null;
  function navegar() {
    if (!ses) return;
    const [nombre, query] = location.hash.slice(1).split("?");
    const v = VISTAS[nombre] ? nombre : "impacto";
    if (vistaActual === "cluster" && v !== "cluster") detenerVivo();
    vistaActual = v;
    $$(".vista").forEach((s) => (s.hidden = s.id !== "v-" + v));
    $$("#menu a[data-vista]").forEach((a) => {
      a.classList.toggle("activo", a.dataset.vista === v);
      if (a.dataset.vista === v) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
    });
    $("#menu").classList.remove("abierto");
    $("#btn-menu").setAttribute("aria-expanded", "false");
    const params = new URLSearchParams(query || "");
    VISTAS[v](!iniciadas.has(v), params);
    iniciadas.add(v);
    document.title = $("#v-" + v + " h2").textContent + " · RutaSegura";
  }
  window.addEventListener("hashchange", navegar);
  $("#btn-menu").addEventListener("click", () => {
    const m = $("#menu");
    m.classList.toggle("abierto");
    $("#btn-menu").setAttribute("aria-expanded", m.classList.contains("abierto"));
  });

  // estado del sistema (barra superior)
  let timerEstado = null;
  async function estadoSistema() {
    const n = $("#estado-sistema");
    try {
      const { data } = await api("/health", { auth: false });
      const todo = data.postgres === "ok" && data.redis === "ok" && data.nodos_activos === data.nodos_total;
      n.className = "estado-sistema " + (todo ? "ok" : data.nodos_activos > 0 ? "parcial" : "mal");
      $(".texto", n).textContent = `${todo ? "Sistema operativo" : "Sistema degradado"} · ${data.nodos_activos}/${data.nodos_total} nodos`;
      return data;
    } catch {
      n.className = "estado-sistema mal";
      $(".texto", n).textContent = "API no disponible";
      return null;
    }
  }

  // ------------------------------------------------------------------ mapas
  function crearMapa(id, zoom = 5) {
    const m = L.map(id, { zoomSnap: 0.5, minZoom: 4, maxBounds: [[-25, -90], [5, -60]] }).setView([-9.4, -75.2], zoom);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18, attribution: "&copy; colaboradores de OpenStreetMap",
    }).addTo(m);
    return m;
  }
  const refrescarMapa = (m) => m && setTimeout(() => m.invalidateSize(), 50);

  // gráfico de barras de 24 h (SVG)
  function graficoHoras(cont, valores, { pico = [], etiqueta = "siniestros" } = {}) {
    vaciar(cont);
    const W = 600, H = 220, pl = 34, pb = 22, pt = 8;
    const max = Math.max(1, ...valores);
    const bw = (W - pl) / 24;
    const s = svg("svg", { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "none" });
    for (let i = 0; i <= 4; i++) {
      const y = pt + (H - pb - pt) * (1 - i / 4);
      s.append(svg("line", { x1: pl, x2: W, y1: y, y2: y, stroke: "#eef1f5" }));
      s.append(svg("text", { x: pl - 4, y: y + 3, "text-anchor": "end" }, fmt((max * i) / 4)));
    }
    valores.forEach((v, h) => {
      const alto = ((H - pb - pt) * v) / max;
      const r = svg("rect", { x: pl + h * bw + 1.5, y: H - pb - alto, width: bw - 3, height: alto, rx: 2,
        class: "barra-h" + (pico.includes(h) ? " pico" : "") });
      r.append(svg("title", {}, `${hh(h)} – ${fmt(v)} ${etiqueta}`));
      s.append(r);
      if (h % 3 === 0) s.append(svg("text", { x: pl + h * bw + bw / 2, y: H - 6, "text-anchor": "middle" }, hh(h)));
    });
    cont.append(s);
  }
  const franjaHoras = (txt) => { const h = parseInt(txt, 10); return isNaN(h) ? [] : [h, (h + 1) % 24, (h + 2) % 24]; };

  function accionSugerida(z) {
    const base = nivelZona(z.ranking) === "alto" ? "Patrullaje PNP y ambulancia SAMU en espera" :
      nivelZona(z.ranking) === "medio" ? "Patrullaje preventivo" : "Vigilancia y monitoreo";
    const clase = (z.clase_principal || "").toUpperCase();
    const extra = clase.includes("ATROPELLO") ? "control peatonal y semaforización" :
      clase.includes("DESPISTE") || clase.includes("VOLCADURA") ? "control de velocidad y señalización de curvas" :
        clase.includes("CHOQUE") ? "control de velocidad en intersecciones" : "control vial";
    return `${base} de ${z.franja_pico_3h}; ${extra}.`;
  }

  // ------------------------------------------------------------------ vista: impacto social
  async function vistaImpacto(primera) {
    if (!primera) return;
    const kpis = $("#kpis");
    cargando(kpis);
    try {
      const r = await resumen();
      $("#pregunta").textContent = r.pregunta;
      const top = r.zonas[0] || {};
      vaciar(kpis).append(
        el("div", { class: "kpi" }, el("div", { class: "valor", text: fmt(r.siniestros_reales) }), el("div", { class: "etiqueta", text: "siniestros fatales reales analizados" })),
        el("div", { class: "kpi alto" }, el("div", { class: "valor", text: fmt(r.fallecidos_reales) }), el("div", { class: "etiqueta", text: "personas fallecidas" })),
        el("div", { class: "kpi alto" }, el("div", { class: "valor", text: fmt(r.pct_fallecidos_top5, 1) + " %" }), el("div", { class: "etiqueta", text: "de los fallecidos se concentra en solo 5 de 15 zonas" })),
        el("div", { class: "kpi medio" }, el("div", { class: "valor", text: r.franja_nacional_3h }), el("div", { class: "etiqueta", text: `franja más crítica del día (${fmt(r.pct_franja_nacional, 1)} % de los siniestros)` })),
        el("div", { class: "kpi" }, el("div", { class: "valor texto", text: top.zona ? top.zona.split(",")[0] : "—" }), el("div", { class: "etiqueta", text: `zona n.° 1 (${top.departamento || ""}) · ${fmt(top.pct_fallecidos || 0, 1)} % de fallecidos` })),
      );
      const pico = franjaHoras(r.franja_nacional_3h);
      graficoHoras($("#graf-horas"), r.siniestros_por_hora, { pico });
      const hmax = r.siniestros_por_hora.indexOf(Math.max(...r.siniestros_por_hora));
      $("#nota-horas").textContent = `En rojo, la franja con más siniestros: ${r.franja_nacional_3h} (${fmt(r.pct_franja_nacional, 1)} % del total). La hora con más casos es ${hh(hmax)}.`;

      const gz = vaciar($("#graf-zonas"));
      const maxPct = Math.max(...r.zonas.map((z) => z.pct_fallecidos), 1);
      r.zonas.slice(0, 10).forEach((z) => {
        const n = nivelZona(z.ranking);
        gz.append(el("div", { class: "fila", role: "button", tabindex: 0, title: "Ver en el mapa",
          onclick: () => (location.hash = "#mapa?zona=" + z.ranking),
          onkeydown: (e) => e.key === "Enter" && (location.hash = "#mapa?zona=" + z.ranking) },
          el("span", { class: "nombre" }, el("span", { class: "rk " + n, text: z.ranking }), " ", z.zona.split(",")[0]),
          el("span", { class: "pista" }, el("span", { class: "relleno " + n, style: { width: (100 * z.pct_fallecidos) / maxPct + "%", display: "block" } })),
          el("span", { class: "pct", text: fmt(z.pct_fallecidos, 1) + "%" })));
      });

      const tb = vaciar($("#tabla-recom tbody"));
      r.zonas.forEach((z, i) => {
        const n = nivelZona(z.ranking);
        tb.append(el("tr", {},
          el("td", {}, el("span", { class: "rk " + n, text: i + 1 })),
          el("td", {}, el("strong", { text: z.zona }), el("br"), el("small", { text: z.departamento })),
          el("td", {}, el("span", { class: "nivel " + n, text: fmt(z.pct_fallecidos, 1) + " %" })),
          el("td", { text: z.franja_pico_3h }),
          el("td", { text: (z.clase_principal || "").toLowerCase() }),
          el("td", { text: accionSugerida(z) }),
          el("td", {}, el("a", { href: "#mapa?zona=" + z.ranking, text: "Ver mapa" }))));
      });
    } catch (e) {
      vaciar(kpis).append(el("p", { class: "error", text: e.message }));
      iniciadas.delete("impacto");
    }
  }

  // ------------------------------------------------------------------ vista: mapa de zonas
  let mapaZ = null;
  const capasZona = {};
  async function vistaMapa(primera, params) {
    if (primera) {
      mapaZ = crearMapa("mapa-zonas");
      try {
        const zs = await zonas();
        const lista = vaciar($("#lista-zonas"));
        zs.forEach((z) => {
          const n = nivelZona(z.ranking);
          const c = L.circle([z.lat, z.lon], { radius: z.radio_medio_km * 1000, color: COLOR[n], weight: 2, fillOpacity: 0.18 }).addTo(mapaZ);
          const m = L.circleMarker([z.lat, z.lon], { radius: 11, color: "#fff", weight: 2, fillColor: COLOR[n], fillOpacity: 1 }).addTo(mapaZ);
          m.bindTooltip(String(z.ranking), { permanent: true, direction: "center", className: "etq-zona" });
          const ir = () => seleccionarZona(z.ranking);
          c.on("click", ir); m.on("click", ir);
          capasZona[z.ranking] = c;
          lista.append(el("li", {}, el("button", { type: "button", "data-rk": z.ranking, onclick: ir },
            el("span", { class: "rk " + n, text: z.ranking }),
            el("span", {}, el("strong", { text: z.distrito }), el("br"), el("small", { text: z.departamento })),
            el("span", { class: "nivel " + n, text: fmt(z.pct_fallecidos_nacional, 1) + "%" }))));
        });
      } catch (e) {
        $("#lista-zonas").append(el("li", { class: "error", text: e.message }));
        iniciadas.delete("mapa");
      }
    }
    refrescarMapa(mapaZ);
    const rk = parseInt(params.get("zona"), 10);
    if (rk) seleccionarZona(rk);
  }

  async function seleccionarZona(rk) {
    $$("#lista-zonas button").forEach((b) => b.classList.toggle("activo", +b.dataset.rk === rk));
    const det = $("#detalle-zona");
    det.classList.remove("vacio");
    cargando(det);
    try {
      const [{ data: z }, r] = await Promise.all([api("/api/zonas/" + rk), resumen().catch(() => null)]);
      const real = r && r.zonas.find((x) => x.ranking === rk);
      const n = nivelZona(rk);
      if (capasZona[rk]) mapaZ.flyToBounds(capasZona[rk].getBounds(), { maxZoom: 10, duration: 0.6 });
      const graf = el("div", { class: "grafico chico", style: { height: "140px" } });
      vaciar(det).append(
        el("h3", {}, el("span", { class: "rk " + n, text: rk }), " ", z.distrito),
        el("span", { class: "nivel " + n, text: n === "alto" ? "Prioridad alta" : n === "medio" ? "Prioridad media" : "Vigilancia" }),
        el("dl", {},
          el("dt", { text: "Ubicación" }), el("dd", { text: `${z.provincia}, ${z.departamento}` }),
          el("dt", { text: "% fallecidos" }), el("dd", { text: fmt(z.pct_fallecidos_nacional, 2) + " % del país" }),
          real && el("dt", { text: "Casos reales" }), real && el("dd", { text: `${fmt(real.siniestros_reales)} siniestros · ${fmt(real.fallecidos_reales)} fallecidos` }),
          el("dt", { text: "Radio medio" }), el("dd", { text: fmt(z.radio_medio_km, 1) + " km" }),
          el("dt", { text: "Franja crítica" }), el("dd", { text: `${z.franja_pico_3h} (pico ${hh(z.hora_pico)})` }),
          el("dt", { text: "Tipo principal" }), el("dd", { text: z.clase_principal }),
          el("dt", { text: "Causa principal" }), el("dd", { text: z.causa_principal })),
        el("h4", { text: "Siniestros por hora en la zona" }), graf,
        el("p", { class: "recomendacion", text: "Acción sugerida: " + accionSugerida(z) }),
        el("div", { class: "acciones" }, el("a", { class: "btn btn-sec btn-chico", href: `#consultar?lat=${z.lat}&lon=${z.lon}&hora=${z.hora_pico}`, text: "🎯 Consultar riesgo aquí" })));
      graficoHoras(graf, z.siniestros_por_hora || [], { pico: franjaHoras(z.franja_pico_3h) });
    } catch (e) {
      vaciar(det).append(el("p", { class: "error", text: e.message }));
    }
  }

  // ------------------------------------------------------------------ vista: consultar riesgo
  let mapaC = null, marcador = null, linea = null;
  function vistaConsultar(primera, params) {
    if (primera) {
      mapaC = crearMapa("mapa-consulta");
      zonas().then((zs) => zs.forEach((z) => L.circle([z.lat, z.lon], { radius: z.radio_medio_km * 1000, color: COLOR[nivelZona(z.ranking)], weight: 1, fillOpacity: 0.08, interactive: false }).addTo(mapaC))).catch(() => {});
      const sel = $("#lugar");
      CIUDADES.forEach(([n, la, lo], i) => sel.append(el("option", { value: i, text: n })));
      sel.addEventListener("change", () => {
        const c = CIUDADES[sel.value];
        if (c) { ponerPunto(c[1], c[2]); predecir(); }
      });
      mapaC.on("click", (e) => { ponerPunto(e.latlng.lat, e.latlng.lng); $("#lugar").value = ""; predecir(); });
      $("#p-hora").addEventListener("input", () => ($("#p-hora-txt").textContent = hh($("#p-hora").value)));
      $("#p-hora").addEventListener("change", () => $("#p-lat").value && predecir());
      $("#form-predict").addEventListener("submit", (e) => { e.preventDefault(); predecir(); });
      $("#btn-ubic").addEventListener("click", () => {
        if (!navigator.geolocation) return toast("Tu navegador no permite geolocalización.", "mal");
        navigator.geolocation.getCurrentPosition(
          (p) => { ponerPunto(p.coords.latitude, p.coords.longitude); predecir(); },
          () => toast("No se pudo obtener tu ubicación (permiso denegado o sin HTTPS).", "mal"), { timeout: 8000 });
      });
    }
    refrescarMapa(mapaC);
    if (params.get("lat")) {
      if (params.get("hora")) { $("#p-hora").value = params.get("hora"); $("#p-hora-txt").textContent = hh(params.get("hora")); }
      ponerPunto(+params.get("lat"), +params.get("lon"));
      mapaC.setView([+params.get("lat"), +params.get("lon")], 10);
      predecir();
    }
  }
  function ponerPunto(lat, lon) {
    $("#p-lat").value = lat.toFixed(4);
    $("#p-lon").value = lon.toFixed(4);
    if (marcador) marcador.setLatLng([lat, lon]); else marcador = L.marker([lat, lon]).addTo(mapaC);
  }
  async function predecir() {
    const lat = parseFloat($("#p-lat").value), lon = parseFloat($("#p-lon").value), hora = parseInt($("#p-hora").value, 10);
    const err = $("#predict-error");
    $("#p-lat").setAttribute("aria-invalid", isNaN(lat)); $("#p-lon").setAttribute("aria-invalid", isNaN(lon));
    if (isNaN(lat) || isNaN(lon)) return mostrarError(err, "Elige un punto en el mapa o ingresa latitud y longitud.");
    mostrarError(err, "");
    const res = $("#resultado");
    cargando(res, "Calculando riesgo…");
    try {
      const [{ data: p, ms }, todas] = await Promise.all([
        api("/api/predict", { method: "POST", body: { lat, lon, hora } }),
        Promise.all([...Array(24).keys()].map((h) => api("/api/predict", { method: "POST", body: { lat, lon, hora: h } }).then((r) => r.data.riesgo).catch(() => null))),
      ]);
      const zs = await zonas().catch(() => []);
      const z = zs.find((x) => x.ranking === p.zona_ranking);
      if (linea) linea.remove();
      if (z) linea = L.polyline([[lat, lon], [z.lat, z.lon]], { color: colorRiesgo(p.riesgo), dashArray: "6 6", weight: 2 }).addTo(mapaC);
      if (marcador) marcador.bindPopup(`Riesgo ${p.nivel}`).openPopup();
      const tira = el("div", { class: "horas24", role: "group", "aria-label": "Riesgo por hora" });
      todas.forEach((r, h) => tira.append(el("span", {
        class: h === hora ? "sel" : "", title: r == null ? hh(h) : `${hh(h)} · riesgo ${r.toFixed(2)} (${nivelRiesgo(r)})`,
        style: { background: r == null ? "#ddd" : colorRiesgo(r), opacity: r == null ? 1 : 0.35 + 0.65 * r },
        onclick: () => { $("#p-hora").value = h; $("#p-hora-txt").textContent = hh(h); predecir(); },
      })));
      const valid = todas.filter((x) => x != null);
      const hMin = todas.indexOf(Math.min(...valid)), hMax = todas.indexOf(Math.max(...valid));
      vaciar(res).append(
        el("div", { class: "cab-nivel " + p.nivel },
          el("div", {}, el("div", { class: "grande", text: "RIESGO " + p.nivel }), el("small", { text: `a las ${hh(hora)}` })),
          el("div", { class: "indice", text: p.riesgo.toFixed(2) })),
        el("div", { class: "medidor", "aria-hidden": "true" }, el("span", { class: "aguja", style: { left: p.riesgo * 100 + "%" } })),
        el("div", { class: "detalle", style: { border: 0, boxShadow: "none", padding: 0 } }, el("dl", {},
          el("dt", { text: "Zona" }), el("dd", { text: `#${p.zona_ranking} · ${p.zona}` }),
          el("dt", { text: "Distancia" }), el("dd", { text: fmt(p.distancia_km, 1) + " km al centro de la zona" }),
          el("dt", { text: "Franja crítica" }), el("dd", { text: p.franja_pico }),
          el("dt", { text: "Tipo frecuente" }), el("dd", { text: p.clase_principal }),
          el("dt", { text: "Causa frecuente" }), el("dd", { text: p.causa_principal }))),
        el("h4", { text: "Riesgo a lo largo del día (clic para cambiar la hora)" }), tira,
        el("div", { class: "horas24-eje" }, el("span", { text: "00h" }), el("span", { text: "06h" }), el("span", { text: "12h" }), el("span", { text: "18h" }), el("span", { text: "23h" })),
        el("p", { class: "recomendacion", text: `Hora más riesgosa en este punto: ${hh(hMax)}. Hora más segura: ${hh(hMin)}.` }),
        el("p", { class: "nota", text: `Cálculo en el servidor: ${fmt(p.calculo_ms, 2)} ms · respuesta total: ${fmt(ms, 0)} ms (meta < 100 ms).` }));
    } catch (e) {
      vaciar(res);
      mostrarError(err, e.message);
    }
  }

  // ------------------------------------------------------------------ vista: siniestros
  let mapaR = null, marcR = null;
  function vistaSiniestros(primera) {
    if (primera) {
      for (const s of ["#f-depto", "#s-depto"]) DEPARTAMENTOS.forEach((d) => $(s).append(el("option", { value: d, text: d })));
      $("#form-filtro").addEventListener("submit", (e) => { e.preventDefault(); cargarSiniestros(); });
      $("#f-depto").addEventListener("change", () => cargarSiniestros());
      $("#form-sin").addEventListener("submit", registrarSiniestro);
      if (ses.rol === "admin") {
        mapaR = crearMapa("mapa-registro", 4.5);
        mapaR.on("click", (e) => {
          $("#s-lat").value = e.latlng.lat.toFixed(4); $("#s-lon").value = e.latlng.lng.toFixed(4);
          if (marcR) marcR.setLatLng(e.latlng); else marcR = L.marker(e.latlng).addTo(mapaR);
        });
      }
      cargarSiniestros();
    }
    refrescarMapa(mapaR);
  }
  async function cargarSiniestros(resaltar) {
    const tb = $("#tabla-sin tbody");
    const dep = $("#f-depto").value, lim = $("#f-lim").value;
    vaciar(tb).append(el("tr", { class: "vacio-fila" }, el("td", { colspan: 7, text: "Cargando…" })));
    try {
      const q = new URLSearchParams({ limit: lim });
      if (dep) q.set("departamento", dep);
      const { data } = await api("/api/siniestros?" + q);
      $("#sin-total").textContent = `${fmt(data.total)} siniestros${dep ? " en " + dep : ""} · mostrando los ${data.devueltos} más recientes.`;
      vaciar(tb);
      if (!data.items.length) tb.append(el("tr", { class: "vacio-fila" }, el("td", { colspan: 7, text: "No hay siniestros con ese filtro." })));
      data.items.forEach((s) => tb.append(el("tr", { class: s.id === resaltar ? "nuevo" : "" },
        el("td", { text: s.id }), el("td", { text: s.departamento || "—" }), el("td", { text: hh(s.hora) }),
        el("td", { text: s.fallecidos }),
        el("td", {}, s.zona_ranking ? el("span", { class: "rk " + nivelZona(s.zona_ranking), text: s.zona_ranking }) : "—"),
        el("td", {}, el("small", { text: `${s.lat.toFixed(4)}, ${s.lon.toFixed(4)}` })),
        el("td", { class: "solo-admin" }, el("button", { class: "btn btn-sec btn-chico", type: "button", "aria-label": "Eliminar siniestro " + s.id,
          onclick: () => eliminarSiniestro(s.id), text: "Eliminar" })))));
    } catch (e) {
      vaciar(tb).append(el("tr", { class: "vacio-fila" }, el("td", { colspan: 7, text: e.message })));
    }
  }
  async function registrarSiniestro(ev) {
    ev.preventDefault();
    const err = $("#sin-error");
    const lat = parseFloat($("#s-lat").value), lon = parseFloat($("#s-lon").value);
    const hora = parseInt($("#s-hora").value, 10), fallecidos = parseInt($("#s-fall").value, 10), departamento = $("#s-depto").value;
    const malos = [];
    if (isNaN(lat) || lat < -19 || lat > 1) malos.push(["#s-lat", "latitud dentro del Perú (−19 a 1)"]);
    if (isNaN(lon) || lon < -82 || lon > -68) malos.push(["#s-lon", "longitud dentro del Perú (−82 a −68)"]);
    if (isNaN(hora) || hora < 0 || hora > 23) malos.push(["#s-hora", "hora entre 0 y 23"]);
    if (isNaN(fallecidos) || fallecidos < 1 || fallecidos > 50) malos.push(["#s-fall", "fallecidos entre 1 y 50"]);
    if (!departamento) malos.push(["#s-depto", "departamento"]);
    $$("#form-sin input, #form-sin select").forEach((i) => i.setAttribute("aria-invalid", "false"));
    malos.forEach(([s]) => $(s).setAttribute("aria-invalid", "true"));
    if (malos.length) return mostrarError(err, "Revisa: " + malos.map((m) => m[1]).join(", ") + ".");
    mostrarError(err, "");
    try {
      const { data } = await api("/api/siniestros", { method: "POST", body: { lat, lon, hora, fallecidos, departamento } });
      toast(`Siniestro #${data.id} registrado y asignado a la zona ${data.zona_ranking_asignada}.`, "ok");
      $("#form-sin").reset();
      if (marcR) { marcR.remove(); marcR = null; }
      delete memo.resumen; iniciadas.delete("impacto");
      $("#f-depto").value = "";
      cargarSiniestros(data.id);
    } catch (e) {
      mostrarError(err, e.status === 403 ? "Tu rol no tiene permiso para registrar siniestros." : e.message);
    }
  }
  async function eliminarSiniestro(id) {
    if (!(await confirmar(`¿Eliminar el siniestro #${id}? Esta acción no se puede deshacer.`))) return;
    try {
      await api("/api/siniestros/" + id, { method: "DELETE" });
      toast(`Siniestro #${id} eliminado.`, "ok");
      delete memo.resumen; iniciadas.delete("impacto");
      cargarSiniestros();
    } catch (e) {
      toast(e.message, "mal");
    }
  }

  // ------------------------------------------------------------------ vista: clúster
  let ws = null, timerHealth = null, serie = [], ultimo = null, reintento = null;
  function vistaCluster(primera) {
    if (primera) $("#form-entrenar").addEventListener("submit", entrenar);
    pintarHealth();
    clearInterval(timerHealth);
    timerHealth = setInterval(pintarHealth, 5000);
    conectarVivo();
    cargarEntrenamientos();
  }
  function detenerVivo() {
    clearInterval(timerHealth);
    clearTimeout(reintento);
    if (ws) { ws.onclose = null; ws.close(); ws = null; }
    const c = $("#ws-estado"); c.textContent = "desconectado"; c.className = "chip";
  }
  async function pintarHealth() {
    const d = await estadoSistema();
    const cont = vaciar($("#servicios"));
    const card = (nombre, ok, det) => el("div", { class: "servicio " + (ok ? "ok" : "mal") },
      el("div", { class: "nombre" }, nombre, " ", el("span", { class: ok ? "ok-txt" : "mal-txt", text: ok ? "● activo" : "● caído" })),
      el("div", { class: "det", text: det }));
    if (!d) return cont.append(card("API coordinadora", false, "Sin respuesta"));
    cont.append(card("API coordinadora", true, "Go · REST + WebSocket · :8080"),
      card("PostgreSQL", d.postgres === "ok", "zonas, siniestros, entrenamientos"),
      card("Redis", d.redis === "ok", "caché de zonas (TTL 60 s)"));
    d.nodos.forEach((n, i) => cont.append(card(`Nodo ML ${i + 1}`, n.activo,
      n.activo ? `${n.addr} · ${fmt(n.puntos)} puntos · ${fmt(n.rtt_ms, 1)} ms` : `${n.addr} · sin respuesta`)));
  }
  function conectarVivo() {
    if (ws || !ses) return;
    const url = (BASE || location.origin).replace(/^http/, "ws") + "/ws/metricas?token=" + encodeURIComponent(ses.token);
    const chip = $("#ws-estado");
    chip.textContent = "conectando…"; chip.className = "chip";
    ws = new WebSocket(url);
    ws.onopen = () => { chip.textContent = "en vivo"; chip.className = "chip ok"; };
    ws.onmessage = (ev) => pintarVivo(JSON.parse(ev.data));
    ws.onclose = () => {
      ws = null; chip.textContent = "reconectando…"; chip.className = "chip mal";
      if (vistaActual === "cluster" && ses) reintento = setTimeout(conectarVivo, 3000);
    };
  }
  function pintarVivo(m) {
    const ahora = Date.now();
    let rps = 0;
    if (ultimo) rps = Math.max(0, (m.peticiones - ultimo.p) / ((ahora - ultimo.t) / 1000));
    ultimo = { p: m.peticiones, t: ahora };
    serie.push(rps); if (serie.length > 60) serie.shift();
    const k = (v, e, c = "") => el("div", { class: "kpi " + c }, el("div", { class: "valor", text: v }), el("div", { class: "etiqueta", text: e }));
    const up = m.uptime_s >= 3600 ? `${Math.floor(m.uptime_s / 3600)} h ${Math.floor((m.uptime_s % 3600) / 60)} min` : `${Math.floor(m.uptime_s / 60)} min ${m.uptime_s % 60} s`;
    vaciar($("#kpis-vivo")).append(k(fmt(m.peticiones), "peticiones atendidas"), k(fmt(rps, 1), "peticiones / s"),
      k(fmt(m.errores_5xx), "errores 5xx", m.errores_5xx ? "alto" : ""), k(fmt(m.goroutines), "goroutines"),
      k(fmt(m.mem_mb, 1) + " MB", "memoria en uso"), k(up, "tiempo activo"));
    // sparkline
    const sp = vaciar($("#spark")), W = 600, H = 90, mx = Math.max(1, ...serie);
    const pts = serie.map((v, i) => `${(i * W) / 59},${H - 4 - ((H - 8) * v) / mx}`).join(" ");
    sp.append(svg("svg", { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "none" },
      svg("polyline", { points: pts, fill: "none", stroke: "#2c5282", "stroke-width": 2 }),
      svg("text", { x: 4, y: 12 }, `máx ${fmt(mx, 1)}/s`)));
    // latencias
    const tb = vaciar($("#tabla-lat tbody"));
    Object.entries(m.latencias || {}).sort((a, b) => b[1].n - a[1].n).forEach(([r, l]) => {
      const ok = l.p95_ms < 100;
      tb.append(el("tr", {}, el("td", {}, el("code", { text: r })), el("td", { text: fmt(l.n) }),
        el("td", { text: fmt(l.p50_ms, 2) + " ms" }), el("td", { text: fmt(l.p95_ms, 2) + " ms" }), el("td", { text: fmt(l.max_ms, 1) + " ms" }),
        el("td", {}, el("span", { class: "nivel " + (ok ? "BAJO" : "ALTO"), text: ok ? "✓ < 100 ms" : "✗" }))));
    });
  }
  async function entrenar(ev) {
    ev.preventDefault();
    const k = parseInt($("#e-k").value, 10), max_iter = parseInt($("#e-it").value, 10);
    const out = $("#res-entreno");
    if (!(k >= 2 && k <= 60) || !(max_iter >= 1 && max_iter <= 200)) {
      vaciar(out).append(el("p", { class: "error", text: "k debe estar entre 2 y 60, e iteraciones entre 1 y 200." }));
      return;
    }
    const b = $("#btn-entrenar");
    b.disabled = true; b.textContent = "Entrenando en 3 nodos…";
    cargando(out, "Repartiendo particiones a los nodos y ejecutando MapReduce…");
    try {
      const { data: r, ms } = await api("/api/entrenar", { method: "POST", body: { k, max_iter } });
      vaciar(out).append(el("div", { class: "kpis kpis-chicos" },
        el("div", { class: "kpi" }, el("div", { class: "valor", text: r.iteraciones }), el("div", { class: "etiqueta", text: r.convergio ? "iteraciones (convergió)" : "iteraciones (no convergió)" })),
        el("div", { class: "kpi" }, el("div", { class: "valor", text: fmt(r.duracion_ms, 0) + " ms" }), el("div", { class: "etiqueta", text: `en ${r.nodos} nodos · ${fmt(r.ms_por_iteracion, 2)} ms/iter` })),
        el("div", { class: "kpi" }, el("div", { class: "valor", text: fmt(r.sse_km2) }), el("div", { class: "etiqueta", text: "SSE (km²)" }))),
        el("p", { class: "nota", text: `Entrenamiento #${r.id} guardado en PostgreSQL · ${r.centroides.length} centroides · respuesta total ${fmt(ms, 0)} ms.` }));
      toast("Entrenamiento completado en el clúster.", "ok");
      cargarEntrenamientos();
    } catch (e) {
      vaciar(out).append(el("p", { class: "error", text: e.status === 403 ? "Tu rol no puede entrenar el modelo." : e.message }));
    } finally {
      b.disabled = false; b.textContent = "Entrenar en el clúster";
    }
  }
  async function cargarEntrenamientos() {
    const tb = $("#tabla-ent tbody");
    try {
      const { data } = await api("/api/entrenamientos");
      vaciar(tb);
      if (!data.length) tb.append(el("tr", { class: "vacio-fila" }, el("td", { colspan: 8, text: "Aún no hay entrenamientos." })));
      data.forEach((e) => tb.append(el("tr", {}, el("td", { text: e.id }), el("td", { text: e.k }), el("td", { text: e.iteraciones }),
        el("td", { text: fmt(e.sse_km2) }), el("td", { text: e.convergio ? "Sí" : "No" }), el("td", { text: fmt(e.duracion_ms, 0) + " ms" }),
        el("td", { text: e.nodos }), el("td", { text: new Date(e.creado).toLocaleString("es-PE") }))));
    } catch (e) {
      vaciar(tb).append(el("tr", { class: "vacio-fila" }, el("td", { colspan: 8, text: e.message })));
    }
  }

  // ------------------------------------------------------------------ arranque
  ses = cargarSesion();
  if (ses) entrar(); else cerrarSesion();
})();
