import os
import re
import uuid
from pathlib import Path

import aiofiles
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings
from app.core.security import verify_api_key

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)

MAX_FILE_SIZE = settings.MAX_FILE_SIZE_MB * 1024 * 1024
ALLOWED_MIME_TYPES = {"application/pdf"}
CHUNK_SIZE = 1024 * 1024  # 1 MB por bloque


def sanitize_filename(filename: str | None) -> str:
    """Extrae solo el nombre base y sustituye caracteres peligrosos."""
    base_name = Path(filename or "documento.pdf").name
    clean_name = re.sub(r"[^a-zA-Z0-9._-]", "_", base_name)
    return clean_name or "documento.pdf"


@router.post("/upload", status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
async def upload_document(
    request: Request,
    file: UploadFile = File(..., description="Archivo PDF de apuntes (máx. 10 MB)"),
    _: str = Depends(verify_api_key),
):
    # Capa 1: Validación de tipo MIME declarado
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Formato inválido. Solo se admiten archivos PDF.",
        )

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    safe_name = sanitize_filename(file.filename)
    unique_filename = f"{uuid.uuid4()}_{safe_name}"
    file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)

    size_counter = 0
    is_first_chunk = True

    try:
        async with aiofiles.open(file_path, "wb") as out_file:
            while content := await file.read(CHUNK_SIZE):
                # Capa 2: Validación de Magic Bytes (firma binaria real del PDF)
                if is_first_chunk:
                    if not content.startswith(b"%PDF-"):
                        raise HTTPException(
                            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                            detail="El contenido real del archivo no es un PDF válido.",
                        )
                    is_first_chunk = False

                # Capa 3: Control estricto de tamaño en streaming
                size_counter += len(content)
                if size_counter > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"El archivo excede el límite de {settings.MAX_FILE_SIZE_MB} MB.",
                    )

                await out_file.write(content)

        if size_counter == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El archivo está vacío.",
            )

    except HTTPException:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise
    except Exception:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno procesando el documento.",
        )
    finally:
        await file.close()

    return {
        "status": "success",
        "message": "Documento ingerido y validado correctamente.",
        "document_id": unique_filename,
        "size_bytes": size_counter,
    }