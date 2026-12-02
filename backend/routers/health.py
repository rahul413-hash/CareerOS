from datetime import UTC, datetime

from fastapi import APIRouter

from schemas import HealthResponse

router = APIRouter(tags=["Health"])


@router.get(
    "/",
    response_model=HealthResponse,
    summary="Health check endpoint",
    description="Returns the health status, service name, and timestamp."
)
def root_health_check() -> HealthResponse:
    """Primary health check endpoint at /."""
    return HealthResponse(
        status="healthy",
        service="CareerOS Backend",
        version="1.0.0",
        timestamp=datetime.now(UTC)
    )


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Alternative health check endpoint",
    description="Dedicated /health route for standard uptime monitors and Kubernetes probes."
)
def health_check() -> HealthResponse:
    """Alternative health check endpoint at /health."""
    return root_health_check()

