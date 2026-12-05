package main

import (
	"crypto/rand"
	"database/sql"
	"encoding/hex"
	"log"
	"net/http"
	"os"
	"strconv"
	"strings"
	"time"

	_ "github.com/lib/pq"
	"github.com/redis/go-redis/v9"
	"siniestros/internal/api"
)

func env(k, d string) string {
	if v := os.Getenv(k); v != "" {
		return v
	}
	return d
}

func envFloat(k string, d float64) float64 {
	if v, err := strconv.ParseFloat(os.Getenv(k), 64); err == nil && v > 0 {
		return v
	}
	return d
}

// secretoJWT lee JWT_SECRET. Si no existe se genera uno aleatorio (los tokens se invalidan al reiniciar)
// y se avisa si es demasiado corto: un secreto débil permite falsificar tokens por fuerza bruta.
func secretoJWT() string {
	s := os.Getenv("JWT_SECRET")
	if s == "" {
		b := make([]byte, 32)
		rand.Read(b)
		log.Print("AVISO: JWT_SECRET no definido; se generó uno aleatorio (defínalo en .env para producción)")
		return hex.EncodeToString(b)
	}
	if len(s) < 32 {
		log.Print("AVISO: JWT_SECRET tiene menos de 32 caracteres; use uno más largo")
	}
	return s
}

func main() {
	db, err := sql.Open("postgres", env("DATABASE_URL", "postgres://siniestros:siniestros@localhost:5432/siniestros?sslmode=disable"))
	if err != nil {
		log.Fatal(err)
	}
	db.SetMaxOpenConns(20)
	for i := 0; ; i++ { // espera a Postgres (útil en docker compose)
		if err = db.Ping(); err == nil {
			break
		}
		if i > 30 {
			log.Fatal("postgres no responde: ", err)
		}
		time.Sleep(time.Second)
	}
	dataDir := env("DATA_DIR", "data")
	if err := api.Migrar(db, dataDir); err != nil {
		log.Fatal("migración: ", err)
	}
	rd := redis.NewClient(&redis.Options{Addr: env("REDIS_ADDR", "localhost:6379"), Password: os.Getenv("REDIS_PASSWORD")})
	origenes := strings.Split(env("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"), ",")
	s, err := api.Nuevo(api.Config{
		DB: db, Redis: rd, DataDir: dataDir,
		Nodos:          strings.Split(env("NODOS", "localhost:9001,localhost:9002,localhost:9003"), ","),
		Secret:         secretoJWT(),
		AllowedOrigins: origenes,
		TrustProxy:     env("TRUST_PROXY", "0") == "1",
		RateRPS:        envFloat("RATE_RPS", 20),
		RateBurst:      envFloat("RATE_BURST", 60),
	})
	if err != nil {
		log.Fatal(err)
	}
	addr := ":" + env("PORT", "8080")
	srv := &http.Server{
		Addr: addr, Handler: s.Handler(),
		ReadHeaderTimeout: 5 * time.Second, // mitiga ataques Slowloris
		IdleTimeout:       120 * time.Second,
		MaxHeaderBytes:    16 << 10,
	}
	log.Printf("API lista en %s  (Swagger: /swagger)  CORS permitido: %v", addr, origenes)
	log.Fatal(srv.ListenAndServe())
}
