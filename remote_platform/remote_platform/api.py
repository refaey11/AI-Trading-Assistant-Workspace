"""Minimal read-only API surface for the remote platform.

Only liveness and API version are exposed. No account, market, decision,
credential, or execution endpoints are implemented in this phase.
"""
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str = "ok"
    api_version: str = "v1"
    execution_enabled: bool = False


def create_app() -> FastAPI:
    app = FastAPI(
        title="Remote Trading Platform API",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    @app.get("/healthz", response_model=HealthResponse, include_in_schema=False)
    def healthz() -> HealthResponse:
        return HealthResponse()

    @app.get("/api/v1/health", response_model=HealthResponse)
    def api_health() -> HealthResponse:
        return HealthResponse()

    return app


app = create_app()
