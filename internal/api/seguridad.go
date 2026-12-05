package api

// Políticas de seguridad de la API concentradora (TB2):
//   1. CORS con lista blanca de orígenes (ALLOWED_ORIGINS) y preflight restringido.
//   2. Verificación de origen en el WebSocket (evita Cross-Site WebSocket Hijacking).
//   3. Autenticación JWT + autorización por rol (admin escribe; lector solo lee).
//   4. Limitación de tasa por IP (token bucket): general y más estricta en /api/login.
//   5. Cabeceras de seguridad y límite de tamaño del cuerpo de la petición.

import (
	"context"
	"log"
	"math"
	"net"
	"net/http"
	"net/url"
	"strconv"
	"strings"
	"sync"
	"time"
)

const maxCuerpo = 64 << 10 // 64 KB: ninguna petición legítima de la API es más grande

// ------------------------------------------------------------------ CORS

// origenPermitido: sin cabecera Origin (curl, Postman, servidor a servidor), mismo host
// que la petición (frontend servido por el proxy) o presente en la lista blanca.
func (s *Servidor) origenPermitido(r *http.Request) bool {
	o := r.Header.Get("Origin")
	if o == "" {
		return true
	}
	if u, err := url.Parse(o); err == nil && u.Host == r.Host {
		return true
	}
	for _, p := range s.AllowedOrigins {
		if p == "*" || strings.EqualFold(strings.TrimRight(p, "/"), o) {
			return true
		}
	}
	return false
}

func (s *Servidor) cors(w http.ResponseWriter, r *http.Request) (terminar bool) {
	o := r.Header.Get("Origin")
	permitido := s.origenPermitido(r)
	w.Header().Add("Vary", "Origin")
	if o != "" && permitido {
		w.Header().Set("Access-Control-Allow-Origin", o)
		w.Header().Set("Access-Control-Allow-Headers", "Authorization, Content-Type")
		w.Header().Set("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
		w.Header().Set("Access-Control-Expose-Headers", "X-Response-Time, X-Cache, Retry-After, X-RateLimit-Limit, X-RateLimit-Remaining")
		w.Header().Set("Access-Control-Max-Age", "600")
	}
	if r.Method == http.MethodOptions {
		if !permitido {
			errj(w, 403, "origen no permitido por la política CORS")
		} else {
			w.WriteHeader(204)
		}
		return true
	}
	// Sin Access-Control-Allow-Origin el navegador bloquea la lectura de la respuesta
	// para orígenes no permitidos. No se usan cookies (solo Bearer), así que no hay CSRF.
	return false
}

// ------------------------------------------------------------------ cabeceras

func cabecerasSeguridad(w http.ResponseWriter, r *http.Request) {
	h := w.Header()
	h.Set("X-Content-Type-Options", "nosniff")
	h.Set("X-Frame-Options", "DENY")
	h.Set("Referrer-Policy", "no-referrer")
	if strings.HasPrefix(r.URL.Path, "/api/") {
		h.Set("Cache-Control", "no-store") // las respuestas con datos/tokens no se guardan en caché del navegador
	}
}

// ------------------------------------------------------------------ rate limiting

// limitador implementa un token bucket por clave (IP). Cada cubeta se rellena a `tasa`
// fichas por segundo hasta `rafaga`. Las cubetas inactivas se eliminan periódicamente.
type limitador struct {
	mu      sync.Mutex
	tasa    float64
	rafaga  float64
	cubetas map[string]*cubeta
}

type cubeta struct {
	fichas float64
	ultima time.Time
}

func nuevoLimitador(tasa, rafaga float64) *limitador {
	l := &limitador{tasa: tasa, rafaga: rafaga, cubetas: map[string]*cubeta{}}
	go func() {
		for range time.Tick(time.Minute) {
			l.mu.Lock()
			for k, c := range l.cubetas {
				if time.Since(c.ultima) > 10*time.Minute {
					delete(l.cubetas, k)
				}
			}
			l.mu.Unlock()
		}
	}()
	return l
}

// permitir consume una ficha. Devuelve si pasa, cuántas quedan y en cuántos segundos hay una nueva.
func (l *limitador) permitir(clave string) (bool, int, int) {
	l.mu.Lock()
	defer l.mu.Unlock()
	ahora := time.Now()
	c, ok := l.cubetas[clave]
	if !ok {
		c = &cubeta{fichas: l.rafaga, ultima: ahora}
		l.cubetas[clave] = c
	}
	c.fichas = math.Min(l.rafaga, c.fichas+ahora.Sub(c.ultima).Seconds()*l.tasa)
	c.ultima = ahora
	if c.fichas < 1 {
		return false, 0, int(math.Ceil((1 - c.fichas) / l.tasa))
	}
	c.fichas--
	return true, int(c.fichas), 0
}

// ipCliente usa X-Real-IP solo si la API está detrás de un proxy de confianza (TRUST_PROXY=1),
// para que un cliente no pueda falsificar su IP y evadir el límite.
func (s *Servidor) ipCliente(r *http.Request) string {
	if s.TrustProxy {
		if ip := strings.TrimSpace(r.Header.Get("X-Real-IP")); ip != "" {
			return ip
		}
	}
	host, _, err := net.SplitHostPort(r.RemoteAddr)
	if err != nil {
		return r.RemoteAddr
	}
	return host
}

func (s *Servidor) limitar(w http.ResponseWriter, r *http.Request) (bloqueado bool) {
	if r.URL.Path == "/health" || strings.HasPrefix(r.URL.Path, "/ws/") {
		return false
	}
	ip := s.ipCliente(r)
	l, clave := s.limGeneral, ip
	if r.URL.Path == "/api/login" {
		l, clave = s.limLogin, "login:"+ip
	}
	ok, quedan, espera := l.permitir(clave)
	w.Header().Set("X-RateLimit-Limit", strconv.Itoa(int(l.rafaga)))
	w.Header().Set("X-RateLimit-Remaining", strconv.Itoa(quedan))
	if !ok {
		w.Header().Set("Retry-After", strconv.Itoa(espera))
		log.Printf("rate-limit: %s bloqueado en %s %s", ip, r.Method, r.URL.Path)
		errj(w, 429, "demasiadas solicitudes, intente de nuevo en "+strconv.Itoa(espera)+" s")
		return true
	}
	return false
}

// ------------------------------------------------------------------ autenticación y roles

type ctxClave struct{}

// auth exige un JWT válido; rol "" = cualquier rol autenticado.
func (s *Servidor) conRol(rol string, h http.HandlerFunc) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		tok, ok := strings.CutPrefix(r.Header.Get("Authorization"), "Bearer ")
		c, err := ValidarClaims(s.Secret, tok)
		if !ok || err != nil {
			errj(w, 401, "se requiere JWT válido (POST /api/login)")
			return
		}
		if rol != "" && c.Rol != rol {
			log.Printf("autorización: %s (rol %s) intentó %s %s", c.Sub, c.Rol, r.Method, r.URL.Path)
			errj(w, 403, "su rol ("+c.Rol+") no tiene permiso para esta operación")
			return
		}
		h(w, r.WithContext(context.WithValue(r.Context(), ctxClave{}, c)))
	}
}

func (s *Servidor) auth(h http.HandlerFunc) http.HandlerFunc  { return s.conRol("", h) }
func (s *Servidor) admin(h http.HandlerFunc) http.HandlerFunc { return s.conRol("admin", h) }

// ------------------------------------------------------------------ validación

var departamentos = map[string]bool{}

func init() {
	for _, d := range strings.Split("AMAZONAS,ANCASH,APURIMAC,AREQUIPA,AYACUCHO,CAJAMARCA,CALLAO,CUSCO,HUANCAVELICA,HUANUCO,ICA,JUNIN,"+
		"LA LIBERTAD,LAMBAYEQUE,LIMA,LORETO,MADRE DE DIOS,MOQUEGUA,PASCO,PIURA,PUNO,SAN MARTIN,TACNA,TUMBES,UCAYALI", ",") {
		departamentos[d] = true
	}
}

func enPeru(lat, lon float64) bool { return lat >= -19 && lat <= 1 && lon >= -82 && lon <= -68 }
