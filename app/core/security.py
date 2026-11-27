import secrets 
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from app.core.config import settings

# Define la cabecera HTTP esperada y habilita el botón "Authorize" en /docs
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

async def verify_api_key(api_key: str | None = Security(api_key_header)) -> str:
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso denegado: falta la cabecera X-API-Key.",
        )

    # Comparación en tiempo constante contra Timing Attacks
    is_valid = secrets.compare_digest(
        api_key.encode("utf-8"),
        settings.API_SECRET_KEY.encode("utf-8"),
    )
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso denegado: API Key inválida.",
        )

    return api_key