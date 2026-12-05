// Configuración del frontend.
// API_BASE vacío = misma origen (nginx reenvía /api, /ws y /health a la API coordinadora).
// Para usar la API directamente desde otro origen: window.RS_CONFIG = { API_BASE: "http://localhost:8080" }
// (ese origen debe estar en ALLOWED_ORIGINS de la API, si no el navegador bloquea la petición por CORS).
window.RS_CONFIG = { API_BASE: "" };
