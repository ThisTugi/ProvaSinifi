"""LLM istemcisi: OpenAI uyumlu Chat Completions (POST {LLM_BASE_URL}/chat/completions).

- Aynı anda en çok MAX_PARALEL_CAGRI çağrı (sağlayıcı başına bir semaphore).
- Ucuz roller isteğe bağlı olarak ayrı sağlayıcıya gidebilir (LLM_UCUZ_BASE_URL + LLM_UCUZ_API_KEY).
- 429 ve 5xx/ağ hatalarında bekle-tekrar dene (Retry-After varsa ona uyar, yoksa üstel bekleme).
- json_cagir: cevabı JSON olarak ayrıştırır, pydantic modeliyle doğrular; bozuksa
  hatayı modele söyleyip bir kez yeniden dener.
- sohbet: ham mesaj + isteğe bağlı araç (tool) tanımları; Başöğretmen döngüsü bunu kullanır.

Anahtar yalnız Authorization başlığına girer; loglara ve hata mesajlarına yazılmaz.
"""
from __future__ import annotations

import asyncio
import json
import logging
import random
import re
from typing import Any, Literal, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from .config import Ayarlar, ayarlar

log = logging.getLogger("prova.llm")

T = TypeVar("T", bound=BaseModel)
ModelSinifi = Literal["guclu", "ucuz"]

TEKRAR_DURUM_KODLARI = {429, 500, 502, 503, 504}
# 429 ama tekrar denemekle düzelmeyen durumlar (bakiye / paket / kota bitti). Z.ai: kod 1113.
KALICI_429 = ("insufficient balance", "no resource package", "insufficient_quota", "\"1113\"", "recharge")


class LLMHatasi(Exception):
    """Tekrar denemelerden sonra da başarısız olan çağrı."""


class JSONHatasi(LLMHatasi):
    """Model iki denemede de geçerli JSON / şemaya uyan çıktı vermedi."""


def _json_ayikla(metin: str) -> Any:
    """Cevaptan JSON çıkarır: düz JSON, ```json blokları ya da ilk {...} / [...] parçası."""
    metin = metin.strip()
    try:
        return json.loads(metin)
    except json.JSONDecodeError:
        pass
    blok = re.search(r"```(?:json)?\s*(.*?)```", metin, re.DOTALL)
    if blok:
        try:
            return json.loads(blok.group(1).strip())
        except json.JSONDecodeError:
            pass
    for ac, kapa in (("{", "}"), ("[", "]")):
        bas, son = metin.find(ac), metin.rfind(kapa)
        if bas != -1 and son > bas:
            try:
                return json.loads(metin[bas : son + 1])
            except json.JSONDecodeError:
                continue
    raise ValueError("Cevapta ayrıştırılabilir JSON yok.")


class _UcNokta:
    """Tek bir sağlayıcı: adres, anahtar, bağlantı ve paralel sınır."""

    def __init__(self, base_url: str, anahtar: str, json_modu: bool, paralel: int,
                 zaman: httpx.Timeout, transport: httpx.AsyncBaseTransport | None) -> None:
        self.anahtar = anahtar
        self.json_modu = json_modu
        # Sağlayıcı temperature'ı reddederse (ör. Claude 5.5: "deprecated") bir kez öğrenilir, sonra gönderilmez.
        self.sicaklik_destekli = True
        self.sinir = asyncio.Semaphore(paralel)
        self.http = httpx.AsyncClient(base_url=base_url.rstrip("/"), timeout=zaman, transport=transport)


class LLMIstemcisi:
    def __init__(
        self,
        a: Ayarlar | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        en_cok_deneme: int = 5,
        taban_bekleme: float = 1.0,
        tavan_bekleme: float = 20.0,
    ) -> None:
        self.a = a or ayarlar()
        self._en_cok_deneme = en_cok_deneme
        self._taban = taban_bekleme
        self._tavan = tavan_bekleme
        zaman = httpx.Timeout(self.a.llm_timeout_sn, connect=10.0)
        # Her sağlayıcının kendi bağlantısı ve paralel sınırı var: biri 429 verince diğeri beklemez.
        self._ana = _UcNokta(self.a.llm_base_url, self.a.llm_api_key.get_secret_value(),
                             self.a.llm_json_modu, self.a.max_paralel_cagri, zaman, transport)
        if self.a.llm_ucuz_ayri:
            json_modu = self.a.llm_json_modu if self.a.llm_ucuz_json_modu is None else self.a.llm_ucuz_json_modu
            self._ucuz = _UcNokta(self.a.llm_ucuz_base_url, self.a.llm_ucuz_api_key.get_secret_value(),
                                  json_modu, self.a.max_paralel_cagri, zaman, transport)
        else:
            if self.a.llm_ucuz_base_url or self.a.llm_ucuz_api_key.get_secret_value():
                log.warning("LLM_UCUZ_BASE_URL ve LLM_UCUZ_API_KEY birlikte dolu değil; ucuz roller ana sağlayıcıyı kullanıyor.")
            self._ucuz = self._ana

    def uc_nokta(self, sinif: ModelSinifi) -> "_UcNokta":
        return self._ucuz if sinif == "ucuz" else self._ana

    async def kapat(self) -> None:
        await self._ana.http.aclose()
        if self._ucuz is not self._ana:
            await self._ucuz.http.aclose()

    def model_adi(self, sinif: ModelSinifi) -> str:
        if sinif == "ucuz":
            return self.a.llm_model_ucuz or self.a.llm_model_guclu
        return self.a.llm_model_guclu

    def _bekleme(self, deneme: int, yanit: httpx.Response | None) -> float:
        if yanit is not None:
            ra = yanit.headers.get("retry-after")
            if ra:
                try:
                    return min(float(ra), self._tavan)
                except ValueError:
                    pass
        return min(self._taban * (2**deneme), self._tavan) * (0.5 + random.random() / 2)

    async def sohbet(
        self,
        mesajlar: list[dict[str, Any]],
        sinif: ModelSinifi = "guclu",
        araclar: list[dict[str, Any]] | None = None,
        json_modu: bool = False,
        sicaklik: float | None = None,
        en_cok_token: int | None = None,
        model: str | None = None,
    ) -> dict[str, Any]:
        """Tek bir chat completion çağrısı; ilk `choices[0].message` sözlüğünü döner.
        `model` verilirse `sinif`ın yerine o model kullanılır (model yoklama için)."""
        if not self.a.llm_ayarli:
            raise LLMHatasi("LLM ayarlı değil: .env içinde LLM_API_KEY, LLM_BASE_URL ve LLM_MODEL_GUCLU gerekli.")
        uc = self.uc_nokta(sinif)
        govde: dict[str, Any] = {"model": model or self.model_adi(sinif), "messages": mesajlar}
        if araclar:
            govde["tools"] = araclar
        if json_modu and uc.json_modu:
            govde["response_format"] = {"type": "json_object"}
        if sicaklik is not None and self.a.llm_sicaklik and uc.sicaklik_destekli:
            govde["temperature"] = sicaklik
        if en_cok_token is not None:
            govde["max_tokens"] = en_cok_token
        basliklar = {"Authorization": f"Bearer {uc.anahtar}"}

        son_hata = ""
        for deneme in range(self._en_cok_deneme):
            yanit: httpx.Response | None = None
            async with uc.sinir:
                try:
                    yanit = await uc.http.post("/chat/completions", json=govde, headers=basliklar)
                except httpx.TransportError as e:
                    son_hata = f"ağ hatası: {type(e).__name__}"
            if yanit is not None:
                if yanit.status_code == 200:
                    veri = yanit.json()
                    try:
                        return veri["choices"][0]["message"]
                    except (KeyError, IndexError, TypeError) as e:
                        raise LLMHatasi("Beklenmeyen cevap biçimi.") from e
                son_hata = f"HTTP {yanit.status_code}"
                if yanit.status_code == 429 and any(k in yanit.text.lower() for k in KALICI_429):
                    raise LLMHatasi("LLM hesabında bakiye/paket yok (HTTP 429, kalıcı); tekrar denenmedi.")
                if (yanit.status_code == 400 and "temperature" in govde
                        and "temperature" in yanit.text.lower()):
                    log.warning("Sağlayıcı temperature kabul etmiyor; bundan sonra gönderilmeyecek.")
                    uc.sicaklik_destekli = False
                    govde.pop("temperature")
                    continue  # aynı denemeyi beklemeden temperature'sız tekrarla
                if yanit.status_code not in TEKRAR_DURUM_KODLARI:
                    # 400/401/403/404: tekrar denemenin anlamı yok. Gövdeyi kısaltıp ver (anahtar içermez).
                    raise LLMHatasi(f"{son_hata}: {yanit.text[:300]}")
            if deneme < self._en_cok_deneme - 1:
                bekle = self._bekleme(deneme, yanit)
                log.warning("LLM çağrısı başarısız (%s), %.1f sn sonra tekrar (%d/%d)",
                            son_hata, bekle, deneme + 1, self._en_cok_deneme)
                await asyncio.sleep(bekle)
        raise LLMHatasi(f"{self._en_cok_deneme} denemeden sonra başarısız: {son_hata}")

    async def modelleri_listele(self, sinif: ModelSinifi = "guclu") -> list[str] | None:
        """GET {base}/models; sağlayıcı desteklemiyorsa ya da hata verirse None."""
        uc = self.uc_nokta(sinif)
        if not (str(uc.http.base_url).strip("/") and uc.anahtar):
            return None
        try:
            yanit = await uc.http.get("/models", headers={"Authorization": f"Bearer {uc.anahtar}"})
            if yanit.status_code != 200:
                return None
            veri = yanit.json().get("data", [])
            return sorted({m["id"] for m in veri if isinstance(m, dict) and m.get("id")}) or None
        except (httpx.HTTPError, ValueError, AttributeError):
            return None

    async def json_cagir(
        self,
        sistem: str,
        kullanici: str | list[dict[str, Any]],
        sema: type[T],
        sinif: ModelSinifi = "guclu",
        sicaklik: float | None = None,
    ) -> T:
        """JSON cevap ister, `sema` ile doğrular; geçersizse hatayı söyleyip bir kez yeniden dener."""
        sema_metni = json.dumps(sema.model_json_schema(), ensure_ascii=False)
        mesajlar: list[dict[str, Any]] = [
            {"role": "system", "content": f"{sistem}\n\nYalnız şu JSON şemasına uyan tek bir JSON nesnesi döndür, başka metin yazma:\n{sema_metni}"},
            {"role": "user", "content": kullanici},
        ]
        son_hata = ""
        for deneme in range(2):
            mesaj = await self.sohbet(mesajlar, sinif=sinif, json_modu=True, sicaklik=sicaklik)
            icerik = mesaj.get("content") or ""
            try:
                return sema.model_validate(_json_ayikla(icerik))
            except (ValueError, ValidationError) as e:
                son_hata = str(e)[:500]
                log.warning("Geçersiz JSON (deneme %d): %s", deneme + 1, son_hata)
                mesajlar += [
                    {"role": "assistant", "content": icerik},
                    {"role": "user", "content": f"Cevabın geçersizdi: {son_hata}\nŞemaya uyan geçerli JSON'u yeniden döndür."},
                ]
        raise JSONHatasi(f"İki denemede de geçerli JSON gelmedi: {son_hata}")


_istemci: LLMIstemcisi | None = None


def istemci() -> LLMIstemcisi:
    """Süreç genelinde tek istemci (paralel sınır herkes için ortak olsun diye)."""
    global _istemci
    if _istemci is None:
        _istemci = LLMIstemcisi()
    return _istemci
