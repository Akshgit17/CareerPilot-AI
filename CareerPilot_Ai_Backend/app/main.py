from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.core.database import close_db, connect_to_db
from app.routers import auth, interview
from app.services.chroma_service import ensure_knowledge_collection


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await connect_to_db()
    await ensure_knowledge_collection()
    yield
    await close_db()


app = FastAPI(
    title="CareerPilot AI Backend",
    version="2.0.0",
    lifespan=lifespan,
)

app.state.limiter = auth.limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"message": exc.detail},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={"message": "Validation failed", "errors": exc.errors()},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"message": f"Server error: {exc}"},
    )


@app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "framework": "fastapi",
        "database": "sqlite",
        "vectorStore": "chromadb",
    }


app.include_router(auth.router)
app.include_router(interview.router)
