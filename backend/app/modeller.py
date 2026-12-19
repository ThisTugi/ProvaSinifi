"""Ortak veri modelleri (API.md'deki biçimlerle uyumlu)."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

Sebep = Literal[
    "yanlis_anahtar", "iki_cevapli", "belirsiz", "ipucu_veriyor",
    "negatif_ayirt_edicilik", "olu_celdirici",
]
Seviye = Literal["guclu", "orta", "zayif"]


class Soru(BaseModel):
    id: int
    metin: str = Field(min_length=1, max_length=2000)
    siklar: dict[str, str]
    anahtar: str

    @field_validator("siklar")
    @classmethod
    def _siklar(cls, v: dict[str, str]) -> dict[str, str]:
        if not 2 <= len(v) <= 6:
            raise ValueError("2 ile 6 arası şık olmalı")
        for k, metin in v.items():
            if len(k) != 1 or not k.isalpha() or not k.isupper():
                raise ValueError(f"Şık harfi tek büyük harf olmalı: {k!r}")
            if not metin.strip() or len(metin) > 500:
                raise ValueError(f"{k} şıkkı boş ya da çok uzun")
        return v

    @model_validator(mode="after")
    def _anahtar(self) -> "Soru":
        if self.anahtar not in self.siklar:
            raise ValueError("Anahtar şıklardan biri olmalı")
        return self

    def ogrenci_metni(self) -> str:
        """Öğrencinin gördüğü hâli: anahtar yok."""
        siklar = "\n".join(f"{k}) {v}" for k, v in self.siklar.items())
        return f"Soru {self.id}: {self.metin}\n{siklar}"


class Bulgu(BaseModel):
    kim: str
    sebep: Sebep
    aciklama: str


class AvciSonucu(BaseModel):
    kim: str
    soru: int
    cevap: str | None
    gerekce: str
    bulgular: list[Bulgu] = []
    ek: dict = {}


class OgrenciSonucu(BaseModel):
    ad: str
    seviye: Seviye
    cevaplar: dict[int, str | None]
    gerekceler: dict[int, str] = {}
    itirazlar: dict[int, str] = {}
    isim: str = ""
    kisilik: str = ""
    hata: str | None = None
