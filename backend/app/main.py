"""Prova Sınıfı backend'i. Uç noktalar API.md'deki sözleşmeye uyar; hepsi /api altında."""
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import kalici, llm
from .api import router as api_rotalari
from .config import ayarlar


@asynccontextmanager
async def omur(_app: FastAPI):
    await kalici.baslat(ayarlar().database_url)
    yield
    await kalici.kapat()
    if llm._istemci is not None:
        await llm._istemci.kapat()


app = FastAPI(title="Prova Sınıfı", version="0.1.0", lifespan=omur)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ayarlar().cors_listesi,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Last-Event-ID"],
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
        "ucuz_ayri_saglayici": a.llm_ucuz_ayri,
        "max_paralel_cagri": a.max_paralel_cagri,
        "veritabani": kalici.acik_mi(),
    }


api.include_router(api_rotalari)
app.include_router(api)
