// Prueba E2E del frontend (Chrome headless + puppeteer-core): recorre la SPA como admin y como lector,
// valida cada flujo y guarda capturas. Requiere el sistema levantado (docker compose up -d).
// Uso:  cd tests/e2e && npm install && node e2e.js [url] [carpeta_capturas]
// CHROME_PATH permite indicar otro navegador (Chrome/Edge).
const puppeteer = require("puppeteer-core");
const path = require("path");
const URL = process.argv[2] || "http://localhost:3000";
const OUT = process.argv[3] || path.join(__dirname, "..", "..", "docs", "evidencias_tb2", "capturas");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const resultados = [];
const ok = (caso, cond, det = "") => { resultados.push({ caso, ok: !!cond, det }); console.log((cond ? "PASA " : "FALLA") + " | " + caso + (det ? " | " + det : "")); };

(async () => {
  const b = await puppeteer.launch({ executablePath: process.env.CHROME_PATH || "C:/Program Files/Google/Chrome/Application/chrome.exe", headless: "new",
    args: ["--window-size=1440,900"], defaultViewport: { width: 1440, height: 900 } });
  const p = await b.newPage();
  const errores = [];
  p.on("console", (m) => { if (m.type() === "error") errores.push(m.text()); });
  p.on("pageerror", (e) => errores.push("pageerror: " + e.message));
  const shot = (n) => p.screenshot({ path: path.join(OUT, n + ".png") });

  // 1. Login con clave incorrecta
  await p.goto(URL, { waitUntil: "networkidle0" });
  await shot("01_login");
  await p.type("#usuario", "admin"); await p.type("#clave", "mala");
  await p.click("#btn-login"); await sleep(600);
  const errLogin = await p.$eval("#login-error", (e) => !e.hidden && e.textContent);
  ok("Login con contraseña incorrecta muestra error", errLogin && errLogin.includes("incorrectos"), errLogin);
  await shot("02_login_error");

  // 2. Login admin
  await p.$eval("#clave", (e) => (e.value = "")); await p.type("#clave", "admin123");
  await p.click("#btn-login");
  await p.waitForSelector("#kpis .kpi", { timeout: 8000 }); await sleep(1500);
  ok("Login admin entra a la app con rol Administrador", (await p.$eval("#usuario-rol", (e) => e.textContent)) === "Administrador");
  const kpis = await p.$$eval("#kpis .kpi .valor", (es) => es.map((e) => e.textContent));
  ok("Impacto social muestra KPIs reales", kpis.length === 5, kpis.join(" | "));
  ok("Tabla de recomendaciones tiene 15 zonas", (await p.$$("#tabla-recom tbody tr")).length === 15);
  await shot("03_impacto_social");
  await p.evaluate(() => window.scrollTo(0, document.body.scrollHeight)); await sleep(300);
  await p.$eval("#tabla-recom", (e) => e.scrollIntoView()); await sleep(300);
  await shot("04_recomendaciones");

  // 3. Mapa de zonas
  await p.goto(URL + "/#mapa?zona=1"); await sleep(3500);
  ok("Mapa dibuja 15 zonas", (await p.$$("#lista-zonas li")).length === 15);
  const det = await p.$eval("#detalle-zona h3", (e) => e.textContent).catch(() => "");
  ok("Detalle de la zona 1 se carga", det.includes("SAN MARTIN"), det);
  await shot("05_mapa_zonas");

  // 4. Consultar riesgo
  await p.goto(URL + "/#consultar?lat=-12.0464&lon=-77.0428&hora=19"); await sleep(3500);
  const nivel = await p.$eval("#resultado .grande", (e) => e.textContent).catch(() => "");
  ok("Consulta de riesgo en Lima a las 19:00 devuelve un nivel", /RIESGO (ALTO|MEDIO|BAJO)/.test(nivel), nivel);
  ok("Tira de 24 horas generada", (await p.$$("#resultado .horas24 span")).length === 24);
  await shot("06_consultar_riesgo");
  await p.select("#lugar", "10"); await sleep(2500); // Juliaca
  const nivel2 = await p.$eval("#resultado .cab-nivel", (e) => e.textContent).catch(() => "");
  ok("Consulta por ciudad rápida (Juliaca) responde", nivel2.includes("RIESGO"), nivel2);
  await p.$eval("#p-lat", (e) => (e.value = "40.4")); await p.$eval("#p-lon", (e) => (e.value = "-3.7"));
  await p.click("#form-predict button[type=submit]"); await sleep(800);
  const errFuera = await p.$eval("#predict-error", (e) => !e.hidden && e.textContent);
  ok("Coordenadas fuera del Perú → mensaje de error", errFuera && errFuera.includes("fuera del Perú"), errFuera);

  // 5. Siniestros: registrar y eliminar
  await p.goto(URL + "/#siniestros"); await sleep(2500);
  const totalAntes = await p.$eval("#sin-total", (e) => e.textContent);
  await p.click("#form-sin button[type=submit]"); await sleep(300);
  const errVal = await p.$eval("#sin-error", (e) => !e.hidden && e.textContent);
  ok("Validación del formulario de registro (campos vacíos)", errVal && errVal.startsWith("Revisa"), errVal);
  await p.type("#s-lat", "-12.07"); await p.type("#s-lon", "-77.05"); await p.type("#s-hora", "19");
  await p.$eval("#s-fall", (e) => (e.value = "2")); await p.select("#s-depto", "LIMA");
  await p.click("#form-sin button[type=submit]"); await sleep(2000);
  const primera = await p.$eval("#tabla-sin tbody tr td", (e) => e.textContent);
  const totalDesp = await p.$eval("#sin-total", (e) => e.textContent);
  ok("Registrar siniestro desde la UI (admin)", totalAntes !== totalDesp, `${totalAntes} → ${totalDesp}; nuevo id ${primera}`);
  await shot("07_siniestros_registro");
  await p.click("#tabla-sin tbody tr button"); await sleep(400);
  await shot("08_confirmar_eliminar");
  await p.click("#dlg-confirmar button[value=si]"); await sleep(2000);
  const totalFin = await p.$eval("#sin-total", (e) => e.textContent);
  ok("Eliminar siniestro con confirmación", totalFin === totalAntes, totalFin);

  // 6. Clúster
  await p.goto(URL + "/#cluster"); await sleep(4500);
  ok("Clúster: 6 servicios activos (API, Postgres, Redis, 3 nodos)", (await p.$$("#servicios .servicio.ok")).length === 6);
  ok("WebSocket de métricas en vivo conectado", (await p.$eval("#ws-estado", (e) => e.textContent)) === "en vivo");
  await p.$eval("#e-it", (e) => (e.value = "30"));
  await p.click("#btn-entrenar"); await p.waitForFunction(() => !document.querySelector("#btn-entrenar").disabled, { timeout: 60000 }); await sleep(800);
  const ent = await p.$eval("#res-entreno", (e) => e.textContent);
  ok("Entrenamiento distribuido desde la UI", ent.includes("guardado en PostgreSQL"), ent.slice(0, 120));
  await sleep(2000);
  await shot("09_cluster_vivo");

  // 7. Rol lector
  await p.click("#btn-salir"); await sleep(500);
  await p.$eval("#usuario", (e) => (e.value = "")); await p.type("#usuario", "analista"); await p.type("#clave", "analista123"); await p.click("#btn-login");
  await p.waitForSelector("#kpis .kpi", { timeout: 8000 });
  await p.goto(URL + "/#siniestros"); await sleep(2000);
  const formVisible = await p.$eval("#form-sin", (e) => getComputedStyle(e).display !== "none");
  const aviso = await p.$eval("#v-siniestros .solo-lector", (e) => getComputedStyle(e).display !== "none");
  ok("Lector: formulario de registro oculto y aviso visible", !formVisible && aviso);
  await shot("10_lector_siniestros");
  // intento directo de escritura con el token del lector (debe responder 403 tras el paso de seguridad)
  const st = await p.evaluate(async () => {
    const s = JSON.parse(sessionStorage.getItem("rs_sesion"));
    const r = await fetch("/api/siniestros", { method: "POST", headers: { Authorization: "Bearer " + s.token, "Content-Type": "application/json" },
      body: JSON.stringify({ lat: -12, lon: -77, hora: 1, fallecidos: 1, departamento: "LIMA" }) });
    return r.status;
  });
  ok("API rechaza escritura de un lector (403)", st === 403, "status " + st);

  // 8. Vista móvil
  await p.setViewport({ width: 390, height: 844, isMobile: true });
  await p.goto(URL + "/#impacto"); await sleep(2500);
  await shot("11_movil_impacto");
  await p.setViewport({ width: 1440, height: 900 });

  const filtrados = errores.filter((e) => !/tile\.openstreetmap|ERR_INTERNET|net::ERR|status of 4\d\d/.test(e));
  ok("Sin errores de JavaScript ni violaciones de CSP en consola", filtrados.length === 0, filtrados.slice(0, 3).join(" || "));
  require("fs").writeFileSync(path.join(OUT, "e2e_resultados.json"), JSON.stringify(resultados, null, 2));
  console.log(`\n${resultados.filter((r) => r.ok).length}/${resultados.length} casos pasan`);
  await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
