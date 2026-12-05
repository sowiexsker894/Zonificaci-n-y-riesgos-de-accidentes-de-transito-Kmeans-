package api

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"errors"
	"strings"
	"time"
)

// JWT HS256 mínimo con la biblioteca estándar.
var b64 = base64.RawURLEncoding

func firmar(secret, data string) string {
	m := hmac.New(sha256.New, []byte(secret))
	m.Write([]byte(data))
	return b64.EncodeToString(m.Sum(nil))
}

func NuevoToken(secret, usuario, rol string, dur time.Duration) string {
	h := b64.EncodeToString([]byte(`{"alg":"HS256","typ":"JWT"}`))
	p, _ := json.Marshal(map[string]any{"sub": usuario, "rol": rol, "exp": time.Now().Add(dur).Unix()})
	body := h + "." + b64.EncodeToString(p)
	return body + "." + firmar(secret, body)
}

// Claims: datos firmados dentro del token.
type Claims struct {
	Sub string `json:"sub"`
	Rol string `json:"rol"`
	Exp int64  `json:"exp"`
}

// ValidarClaims comprueba la firma HMAC-SHA256 (comparación en tiempo constante) y la expiración.
func ValidarClaims(secret, tok string) (Claims, error) {
	var c Claims
	p := strings.Split(tok, ".")
	if len(p) != 3 || !hmac.Equal([]byte(firmar(secret, p[0]+"."+p[1])), []byte(p[2])) {
		return c, errors.New("token inválido")
	}
	raw, err := b64.DecodeString(p[1])
	if err != nil {
		return c, err
	}
	if json.Unmarshal(raw, &c) != nil || time.Now().Unix() > c.Exp {
		return c, errors.New("token expirado")
	}
	return c, nil
}

func ValidarToken(secret, tok string) (usuario string, err error) {
	c, err := ValidarClaims(secret, tok)
	return c.Sub, err
}
