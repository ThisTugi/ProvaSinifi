"""Prova Sınıfı backend'i. Uç noktalar API.md'deki sözleşmeye uyar; hepsi /api altında."""
from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import ayarlar

app = FastAPI(title="Prova Sınıfı", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ayarlar().cors_listesi,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

api = APIRouter(prefix="/api")


@api.get("/health")
def health() -> dict:
    a = ayarlar()
    # Anahtarın kendisi değil, yalnız ayarlı olup olmadığı döner.
    return {
        "durum": "ok",
        "llm_ayarli": a.llm_ayarli,
        "model_guclu": a.llm_model_guclu or None,
        "model_ucuz": a.llm_model_ucuz or None,
        "max_paralel_cagri": a.max_paralel_cagri,
    }


app.include_router(api)
