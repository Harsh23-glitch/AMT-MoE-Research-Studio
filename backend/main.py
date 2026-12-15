import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Research Studio API", version="0.1.0")
app.add_middleware(CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(","),
    allow_methods=["GET"], allow_headers=["Content-Type"])

@app.get("/health")
def health():
    return {"status": "operational", "inference_enabled": False}

@app.get("/api/evaluation")
def evaluation():
    return {"status": "pending", "results": []}
