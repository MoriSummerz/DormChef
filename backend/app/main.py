from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from app.core.database import check_database_connection
from app.routers import kitchen, recipes, search

app = FastAPI(
    title="DormChef API",
    version="0.1.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/health/ready")
def readiness() -> dict[str, str]:
    try:
        check_database_connection()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ok"}


app.include_router(recipes.router, prefix="/api/recipes", tags=["recipes"])
app.include_router(kitchen.router, prefix="/api/kitchen", tags=["kitchen"])
app.include_router(search.router, prefix="/api/search", tags=["search"])
