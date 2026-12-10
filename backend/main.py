"""Gerador de Sites com IA — back-end em Python + FastAPI.

Roda com:  uvicorn backend.main:app --reload --port 8000
Front-end servido em / (pasta frontend/).
"""
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.ai_client import generate_site

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
GENERATED_DIR = BASE_DIR / "data" / "generated"
GENERATED_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Gerador de Sites com IA")


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "site"
    return slug[:60]


class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=3, description="Descrição do site desejado")
    style: str = "moderno"
    provider: str = "auto"  # auto | gemini | claude | local
    api_key: str | None = None  # opcional, só para esta geração, não é salva


class SaveRequest(BaseModel):
    name: str = Field(..., min_length=1)
    html: str = Field(..., min_length=10)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "gemini_configurado": bool(os.getenv("GEMINI_API_KEY")),
        "claude_configurado": bool(os.getenv("ANTHROPIC_API_KEY")),
    }


@app.post("/api/generate")
async def generate(req: GenerateRequest):
    if req.provider not in ("auto", "gemini", "claude", "local"):
        raise HTTPException(400, "Provedor inválido. Use auto, gemini, claude ou local.")
    try:
        html_code, used = await generate_site(
            req.prompt, req.style, req.provider, req.api_key
        )
    except RuntimeError as e:
        raise HTTPException(502, str(e))
    name = slugify(req.prompt)
    (GENERATED_DIR / f"{name}.html").write_text(html_code, encoding="utf-8")
    return {"html": html_code, "provider_used": used, "saved_as": f"{name}.html"}


@app.get("/api/saved")
def list_saved():
    files = sorted(p.name for p in GENERATED_DIR.glob("*.html"))
    return {"saved": files}


@app.get("/api/saved/{name}")
def get_saved(name: str):
    path = GENERATED_DIR / f"{slugify(name)}.html"
    if not path.exists():
        raise HTTPException(404, "Criação não encontrada.")
    return FileResponse(path, media_type="text/html")


@app.post("/api/save")
def save(req: SaveRequest):
    name = slugify(req.name)
    (GENERATED_DIR / f"{name}.html").write_text(req.html, encoding="utf-8")
    return {"saved_as": f"{name}.html"}


# Front-end (HTML/CSS/JS puro) servido na raiz
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
