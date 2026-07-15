import logging
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import verify_api_access
from app.database import get_db
from app.models import TelemetryLog
from app.schemas import TelemetryCreate, TelemetryResponse

# Create router
router = APIRouter()

# Setup logger
logger = logging.getLogger("telemetry-stream-api")

@router.post(
    "/telemetry",
    response_model=TelemetryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest logs and telemetry metrics",
    description="Ingest systems telemetry safely and log transaction details."
)
async def ingest_telemetry(
    payload: TelemetryCreate,
    client_identity: str = Depends(verify_api_access),
    db: AsyncSession = Depends(get_db)
):
    """
    Ingestion endpoint that validates security token, sanitizes payload,
    stores log in the database, and produces structured transaction logs.
    """
    # 1. Create model instance
    db_log = TelemetryLog(
        timestamp=payload.timestamp,
        service_name=payload.service_name,
        log_level=payload.log_level.value,
        message=payload.message,
        metadata_dict=payload.metadata
    )

    # 2. Save model to database
    db.add(db_log)
    await db.commit()
    await db.refresh(db_log)

    # 3. Log structured transaction details for trace logs
    logger.info(
        "Ingestion Success - Client: %s | DB_ID: %d | Service: %s | Level: %s | Msg: %s | Meta: %s",
        client_identity,
        db_log.id,
        payload.service_name,
        payload.log_level.value,
        payload.message,
        str(payload.metadata)
    )

    return db_log
