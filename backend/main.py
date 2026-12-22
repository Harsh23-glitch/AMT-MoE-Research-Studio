import os
from typing import Literal, Annotated
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, StringConstraints, Field

from contextlib import asynccontextmanager
from sqlalchemy import text, inspect
from sqlalchemy.exc import SQLAlchemyError
from database import Base, engine
from journal_demo import router as journal_router
from signal_baseline import EXAMPLES, load_artifact, predict

artifact = load_artifact()

@asynccontextmanager
async def lifespan(app: FastAPI):
    if engine is not None:
        Base.metadata.create_all(engine)
    yield

app = FastAPI(title="Research Studio API", version="0.4.0", lifespan=lifespan)

@app.get("/ready")
def readiness():
    if engine is None:
        return JSONResponse(status_code=503, content={"database": "not_configured"})
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            tables = set(inspect(connection).get_table_names())
        if not {"accounts", "experiments"}.issubset(tables):
            return JSONResponse(status_code=503, content={"database": "schema_pending"})
        return {"database": "ready", "inference_enabled": artifact is not None}
    except SQLAlchemyError:
        return JSONResponse(status_code=503, content={"database": "unavailable"})

app.add_middleware(CORSMiddleware,
    allow_origins=[s.strip() for s in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",") if s.strip()],
    allow_methods=["GET", "POST"], allow_headers=["Content-Type", "Authorization"])

from auth import router as auth_router
app.include_router(auth_router)
app.include_router(journal_router)

SampleText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]

class DemoSample(BaseModel):
    model_config = ConfigDict(extra="forbid")
    language: Literal["English", "Hindi", "Hinglish"]
    text: SampleText
    fictional: Literal[True]

@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"detail": "Invalid demonstration input."})

@app.get("/health")
def health():
    return {"status": "operational", "inference_enabled": artifact is not None}

@app.get("/api/evaluation")
def evaluation():
    return {"status": "synthetic_baseline_evaluated" if artifact else "pending", "results": [artifact["evaluation"]] if artifact else []}

@app.post("/api/screening/validate")
def validate_sample(sample: DemoSample):
    return {"status": "validated", "inference_enabled": False, "predictions": None}

@app.get("/api/research/examples")
def research_examples():
    return {"model_available": artifact is not None, "examples": [{"id":k,"text":v} for k,v in EXAMPLES.items()]}

class ResearchExample(BaseModel):
    model_config = ConfigDict(extra="forbid")
    example_id: Literal["context", "ordinary", "unusual"]

@app.post("/api/research/predict")
def research_predict(sample: ResearchExample):
    if artifact is None:
        return JSONResponse(status_code=503,content={"detail":"Research model unavailable"})
    return {"model_id":artifact["model_id"],"scope":"Fictional English examples only; synthetic research baseline",**predict(EXAMPLES[sample.example_id],artifact)}

@app.get("/api/temporal/demo")
def temporal(period: Literal["Daily", "Weekly", "Monthly"] = "Weekly"):
    values = {"Daily": [3,5,2,6,4,7,5], "Weekly": [12,18,14,22], "Monthly": [42,56,49]}
    return {"period": period, "values": values[period], "fictional": True}

@app.get("/api/capabilities")
def capabilities():
    return {"mode": "demonstration", "inference_enabled": artifact is not None,
            "clinical_storage_enabled": False, "authentication_enabled": bool(os.getenv("DATABASE_URL") and len(os.getenv("JWT_SECRET", "")) >= 32)}

# The hosted container serves the compiled research dashboard on the same origin.
from pathlib import Path
from fastapi.staticfiles import StaticFiles
static_dir = Path(__file__).parent / "static"
if static_dir.is_dir():
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="dashboard")
