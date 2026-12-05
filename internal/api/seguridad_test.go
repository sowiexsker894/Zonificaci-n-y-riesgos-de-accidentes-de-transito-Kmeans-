package api

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

// servidorPrueba: políticas de seguridad activas y sin base de datos (las rutas probadas
// rechazan la petición antes de llegar a Postgres).
func servidorPrueba() (*Servidor, http.Handler) {
	s := base(Config{Secret: "secreto-de-prueba-con-32-caracteres!", AllowedOrigins: []string{"http://localhost:3000"}, RateRPS: 1000, RateBurst: 1000})
	return s, s.Handler()
}

func pedir(h http.Handler, metodo, ruta, cuerpo string, cab map[string]string) *httptest.ResponseRecorder {
	r := httptest.NewRequest(metodo, ruta, strings.NewReader(cuerpo))
	r.RemoteAddr = "10.0.0.1:5555"
	for k, v := range cab {
		r.Header.Set(k, v)
	}
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	return w
}

func TestAutorizacionPorRol(t *testing.T) {
	s, h := servidorPrueba()
	lector := "Bearer " + NuevoToken(s.Secret, "analista", "lector", time.Minute)
	admin := "Bearer " + NuevoToken(s.Secret, "admin", "admin", time.Minute)
	falso := "Bearer " + NuevoToken("otro-secreto", "admin", "admin", time.Minute)
	casos := []struct {
		nombre, metodo, ruta, cuerpo, token string
		esperado                            int
	}{
		{"sin token no registra", "POST", "/api/siniestros", `{}`, "", 401},
		{"token con firma falsa", "POST", "/api/siniestros", `{}`, falso, 401},
		{"lector no registra", "POST", "/api/siniestros", `{}`, lector, 403},
		{"lector no elimina", "DELETE", "/api/siniestros/5", ``, lector, 403},
		{"lector no entrena", "POST", "/api/entrenar", `{"k":15}`, lector, 403},
		{"admin: datos incompletos → 400", "POST", "/api/siniestros", `{"lat":-12}`, admin, 400},
		{"admin: fuera del Perú → 400", "POST", "/api/siniestros", `{"lat":40.4,"lon":-3.7,"hora":3,"fallecidos":1,"departamento":"LIMA"}`, admin, 400},
		{"admin: fallecidos imposibles → 400", "POST", "/api/siniestros", `{"lat":-12,"lon":-77,"hora":3,"fallecidos":999,"departamento":"LIMA"}`, admin, 400},
		{"admin: departamento inválido → 400", "POST", "/api/siniestros", `{"lat":-12,"lon":-77,"hora":3,"fallecidos":1,"departamento":"<script>"}`, admin, 400},
		{"admin: id no numérico → 400", "DELETE", "/api/siniestros/1;DROP", ``, admin, 400},
		{"admin: k fuera de rango → 400", "POST", "/api/entrenar", `{"k":500}`, admin, 400},
	}
	for _, c := range casos {
		cab := map[string]string{}
		if c.token != "" {
			cab["Authorization"] = c.token
		}
		if w := pedir(h, c.metodo, c.ruta, c.cuerpo, cab); w.Code != c.esperado {
			t.Errorf("%s: esperado %d, obtenido %d (%s)", c.nombre, c.esperado, w.Code, w.Body.String())
		}
	}
}

func TestCORSListaBlanca(t *testing.T) {
	_, h := servidorPrueba()
	pre := map[string]string{"Access-Control-Request-Method": "POST"}

	pre["Origin"] = "http://localhost:3000"
	w := pedir(h, "OPTIONS", "/api/siniestros", "", pre)
	if w.Code != 204 || w.Header().Get("Access-Control-Allow-Origin") != "http://localhost:3000" {
		t.Errorf("origen permitido: código %d, ACAO %q", w.Code, w.Header().Get("Access-Control-Allow-Origin"))
	}

	pre["Origin"] = "http://sitio-malicioso.com"
	w = pedir(h, "OPTIONS", "/api/siniestros", "", pre)
	if w.Code != 403 || w.Header().Get("Access-Control-Allow-Origin") != "" {
		t.Errorf("origen no permitido: código %d, ACAO %q", w.Code, w.Header().Get("Access-Control-Allow-Origin"))
	}

	w = pedir(h, "POST", "/api/predict", `{}`, map[string]string{"Origin": "http://sitio-malicioso.com"})
	if w.Header().Get("Access-Control-Allow-Origin") != "" {
		t.Error("una respuesta a un origen no permitido no debe llevar Access-Control-Allow-Origin")
	}
}

func TestOrigenWebSocket(t *testing.T) {
	s, _ := servidorPrueba()
	r := httptest.NewRequest("GET", "http://api:8080/ws/metricas", nil)
	r.Header.Set("Origin", "http://sitio-malicioso.com")
	if s.origenPermitido(r) {
		t.Error("WebSocket desde un origen ajeno debe rechazarse")
	}
	r.Header.Set("Origin", "http://api:8080")
	if !s.origenPermitido(r) {
		t.Error("WebSocket desde el mismo host debe aceptarse")
	}
}

func TestLimiteLogin(t *testing.T) {
	_, h := servidorPrueba()
	for i := 1; i <= 5; i++ {
		if w := pedir(h, "POST", "/api/login", `{}`, nil); w.Code != 400 {
			t.Fatalf("intento %d: esperado 400, obtenido %d", i, w.Code)
		}
	}
	w := pedir(h, "POST", "/api/login", `{}`, nil)
	if w.Code != 429 || w.Header().Get("Retry-After") == "" {
		t.Errorf("6.º intento en el mismo minuto: esperado 429 con Retry-After, obtenido %d", w.Code)
	}
}

func TestLimiteGeneral(t *testing.T) {
	s := base(Config{Secret: "x", RateRPS: 1, RateBurst: 3})
	h := s.Handler()
	codigos := []int{}
	for i := 0; i < 4; i++ {
		codigos = append(codigos, pedir(h, "GET", "/api/zonas/999", "", nil).Code)
	}
	if codigos[3] != 429 {
		t.Errorf("la 4.ª petición con ráfaga 3 debe dar 429, códigos: %v", codigos)
	}
	// otra IP no se ve afectada
	r := httptest.NewRequest("GET", "/api/zonas/999", nil)
	r.RemoteAddr = "10.0.0.2:1"
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	if w.Code == 429 {
		t.Error("el límite debe ser por IP")
	}
}

func TestIPNoFalsificable(t *testing.T) {
	s := base(Config{Secret: "x"})
	r := httptest.NewRequest("GET", "/", nil)
	r.RemoteAddr = "10.0.0.9:1"
	r.Header.Set("X-Real-IP", "1.2.3.4")
	if s.ipCliente(r) != "10.0.0.9" {
		t.Error("sin TRUST_PROXY no se debe confiar en X-Real-IP")
	}
	s.TrustProxy = true
	if s.ipCliente(r) != "1.2.3.4" {
		t.Error("con TRUST_PROXY se debe usar X-Real-IP")
	}
}

func TestCabecerasYTamano(t *testing.T) {
	s, h := servidorPrueba()
	w := pedir(h, "GET", "/api/zonas/999", "", nil)
	for k, v := range map[string]string{"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Cache-Control": "no-store"} {
		if w.Header().Get(k) != v {
			t.Errorf("cabecera %s = %q, esperado %q", k, w.Header().Get(k), v)
		}
	}
	admin := "Bearer " + NuevoToken(s.Secret, "admin", "admin", time.Minute)
	grande := `{"lat":-12,"lon":-77,"hora":1,"fallecidos":1,"departamento":"` + strings.Repeat("A", 70<<10) + `"}`
	if w := pedir(h, "POST", "/api/siniestros", grande, map[string]string{"Authorization": admin}); w.Code != 400 {
		t.Errorf("cuerpo de 70 KB: esperado 400, obtenido %d", w.Code)
	}
}

func TestClaimsRol(t *testing.T) {
	c, err := ValidarClaims("s", NuevoToken("s", "analista", "lector", time.Minute))
	if err != nil || c.Rol != "lector" || c.Sub != "analista" {
		t.Fatalf("claims incorrectos: %+v %v", c, err)
	}
}
