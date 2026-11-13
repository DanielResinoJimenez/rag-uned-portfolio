from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# 1. SEGURIDAD: Configuración de Rate Limiting
# Se usa IP remota para identificar a los usuarios y evitar ataques DDoS

limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="RAG UNED API",
    description="API segura para procesamiento de apuntes con IA",
    version="1.0.0"
)

# Inyectamos el limitador en la aplicación

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# 2. SEGURIDAD: Configuración estricta de CORS (Cross-Origin Resource Sharing)
# Lista blanca de orígenes permitidos. Evita ataques CSRF y que 
# dominios maliciosos consuman tu API.

origins = [
    "http://localhost:3000", 
    # "https://tu-portfolio-real.com"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,       # Solo peticiones de la lista blanca
    allow_credentials=True,
    allow_methods=["GET", "POST"], # Principio de Mínimo Privilegio (evitamos PUT/DELETE por ahora)
    allow_headers=["*"], 
)

# 3. OPTIMIZACIÓN: Endpoint asíncrono de comprobación (Health Check)

@app.get("/api/health")
@limiter.limit("10/minute") # Límite: 10 peticiones por minuto por IP
async def health_check(request: Request):
    """
    Devuelve el estado del servidor.
    Al ser 'async', FastAPI libera el hilo mientras procesa, permitiendo
    miles de conexiones simultáneas usando muy poca RAM.
    """
    return {"status": "ok", "message": "Servidor seguro operando correctamente"}