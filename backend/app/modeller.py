"""Ortak veri modelleri (API.md'deki biçimlerle uyumlu)."""
from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

Sebep = Literal[
    "yanlis_anahtar", "iki_cevapli", "belirsiz", "ipucu_veriyor",
    "negatif_ayirt_edicilik", "olu_celdirici",
]
Seviye = Literal["guclu", "orta", "zayif"]

# Soru görseli: PDF içindeki şekil/grafik, frontend'de PNG/JPEG data URL'e çevrilir.
# Nginx gövde sınırı 1 MB olduğu için görsel başına sınır küçük tutulur (frontend küçültür).
GORSEL_EN_COK = 350_000
_GORSEL_ONEK = re.compile(r"^data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+$")
# Metni bir görsele dayanan soru (görsel yoksa Başöğretmen veri uydurmamalı).
# "şekil" tek başına yetmez: "yan yana olacak şekilde" gibi ifadeler görsele dayanmaz.
_GORSEL_IFADESI = re.compile(
    r"(grafi[kğ]|tablo|diyagram|görsel|resim|harita|şekildeki|şekilde (verilen|gösterilen)|"
    r"şekl[ie](ne)? göre|(aşağıdaki|yukarıdaki|verilen|yandaki) şekil)", re.I)


class Soru(BaseModel):
    id: int
    metin: str = Field(min_length=1, max_length=2000)
    siklar: dict[str, str]
    anahtar: str
    gorsel: str | None = None

    @field_validator("gorsel")
    @classmethod
    def _gorsel(cls, v: str | None) -> str | None:
        if v is None or not v.strip():
            return None
        if len(v) > GORSEL_EN_COK:
            raise ValueError(f"Görsel çok büyük (en çok {GORSEL_EN_COK // 1000} KB); küçültüp gönderin")
        if not _GORSEL_ONEK.match(v):
            raise ValueError("Görsel data:image/png|jpeg|webp;base64,... biçiminde olmalı")
        return v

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
        ek = f"\n[Bu sorunun görseli ekte: 'Soru {self.id} görseli'.]" if self.gorsel else ""
        return f"Soru {self.id}: {self.metin}{ek}\n{siklar}"

    @property
    def gorsel_eksik(self) -> bool:
        """Metin bir şekle/grafiğe dayanıyor ama görsel gelmemiş."""
        return self.gorsel is None and bool(_GORSEL_IFADESI.search(self.metin))


def icerik(metin: str, sorular: list[Soru]) -> str | list[dict[str, Any]]:
    """LLM kullanıcı mesajı: görsel yoksa düz metin (eski davranış), varsa metin + soru görselleri."""
    gorselli = [s for s in sorular if s.gorsel]
    if not gorselli:
        return metin
    parcalar: list[dict[str, Any]] = [{"type": "text", "text": metin}]
    for s in gorselli:
        parcalar.append({"type": "text", "text": f"Soru {s.id} görseli:"})
        parcalar.append({"type": "image_url", "image_url": {"url": s.gorsel}})
    return parcalar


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
