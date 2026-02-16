"""
Health check endpoint.
Returns service status with component health (database, storage).
"""
import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from src.config import get_settings
from src.database import check_db_health
from src.storage import check_storage_health
from src.schemas.health import ComponentHealth, HealthResponse, HealthStatus

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    tags=["Health"],
    summary="Health Check",
    description="Returns the health status of the service and its components.",
)
async def health_check():
    """Check health of all service components concurrently."""
    # Run health checks concurrently
    db_result, storage_result = await asyncio.gather(
        check_db_health(),
        asyncio.to_thread(check_storage_health),
    )

    db_component = ComponentHealth(
        status=HealthStatus(db_result["status"]),
        latency_ms=db_result.get("latency_ms"),
        message=db_result.get("message"),
    )
    storage_component = ComponentHealth(
        status=HealthStatus(storage_result["status"]),
        latency_ms=storage_result.get("latency_ms"),
        message=storage_result.get("message"),
    )

    components = {
        "database": db_component,
        "storage": storage_component,
    }

    # Determine overall status
    statuses = [c.status for c in components.values()]
    if all(s == HealthStatus.HEALTHY for s in statuses):
        overall = HealthStatus.HEALTHY
    elif all(s == HealthStatus.UNHEALTHY for s in statuses):
        overall = HealthStatus.UNHEALTHY
    else:
        overall = HealthStatus.DEGRADED

    settings = get_settings()
    response = HealthResponse(
        status=overall,
        timestamp=datetime.now(timezone.utc),
        version=settings.app_version,
        components=components,
    )

    status_code = 503 if overall == HealthStatus.UNHEALTHY else 200
    return JSONResponse(content=response.model_dump(mode="json"), status_code=status_code)
