from fastapi import FastAPI, HTTPException
from app.agent import run_diagnosis
from app.config import settings
from app.schemas import DiagnoseRequest, DiagnoseResponse

app = FastAPI(
    title="Linux & Container Ops Agent",
    description="Read-only SRE diagnostic agent for RHEL, Podman, Docker, and systemd.",
    version="1.0.0",
)


@app.get("/health")
async def health_check() -> dict[str, str | None]:
    runtime = settings.resolve_runtime()
    return {
        "status": "healthy" if runtime else "degraded",
        "container_runtime": runtime,
        "model": settings.OPENAI_MODEL,
    }


@app.post("/api/v1/diagnose", response_model=DiagnoseResponse)
async def diagnose_incident(request: DiagnoseRequest) -> DiagnoseResponse:
    try:
        return await run_diagnosis(
            query=request.query,
            environment=request.environment,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Diagnosis failed: {exc}",
        ) from exc
