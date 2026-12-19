"""Ayarlar: ortam değişkenlerinden ve repo kökündeki .env dosyasından okunur.

API anahtarı yalnız .env / ortamda durur; koda ya da loglara yazılmaz.
"""
from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_KOKU = Path(__file__).resolve().parents[2]


class Ayarlar(BaseSettings):
    model_config = SettingsConfigDict(
        # Önce backend/.env, sonra repo kökündeki .env (ikisi de .gitignore'da).
        env_file=(REPO_KOKU / ".env", REPO_KOKU / "backend" / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_api_key: SecretStr = Field(default=SecretStr(""))
    llm_model_guclu: str = ""
    llm_model_ucuz: str = ""
    # OpenAI uyumlu uç nokta (…/v1). Varsayılan YOK: boşsa hiçbir çağrı yapılmaz
    # (anahtar yanlışlıkla başka bir sağlayıcıya gitmesin).
    llm_base_url: str = ""
    # İsteğe bağlı: ucuz roller (Sınıf, Mal) için ayrı sağlayıcı. İkisi de doluysa kullanılır,
    # biri boşsa ucuz roller de ana sağlayıcıya gider (ana anahtar başka adrese hiç gitmez).
    llm_ucuz_base_url: str = ""
    llm_ucuz_api_key: SecretStr = Field(default=SecretStr(""))
    # Boşsa LLM_JSON_MODU'nu izler.
    llm_ucuz_json_modu: bool | None = None
    # Sağlayıcı response_format=json_object desteklemiyorsa false yapın.
    llm_json_modu: bool = True
    llm_timeout_sn: float = 90.0
    # Bazı modeller temperature kabul etmez (400 verir); öyleyse false yapın.
    llm_sicaklik: bool = True
    # Boşsa kalıcılık kapalı (bellek içi). docker-compose bunu POSTGRES_PASSWORD'dan kurar.
    database_url: str = ""
    max_paralel_cagri: int = Field(default=4, ge=1, le=16)
    cors_origins: str = "http://localhost:5173"
    # Aynı anda en çok kaç sınav çalışması (LLM kotası için).
    es_zamanli_calisma: int = Field(default=2, ge=1, le=10)
    # Demo sınavı; boşsa backend/app/veri/ornek_sinav.json.
    ornek_sinav_yolu: str = ""
    # Çalışma kayıtları (tekrar oynatma); boşsa backend/app/veri/kayitlar.
    kayit_klasoru: str = ""
    # Doluysa API'den başlatılan her başarılı gerçek çalışma bu adla kaydedilir (ör. "son"); boşsa kaydedilmez.
    otomatik_kayit_adi: str = ""

    @field_validator("llm_ucuz_json_modu", mode="before")
    @classmethod
    def _bos_none(cls, v):
        # .env'de "LLM_UCUZ_JSON_MODU=" boş bırakılırsa "ayarlanmamış" say.
        return None if isinstance(v, str) and not v.strip() else v

    @field_validator("llm_base_url", "llm_ucuz_base_url")
    @classmethod
    def _url(cls, v: str) -> str:
        v = (v or "").strip().rstrip("/")
        if v and not v.startswith("https://") and not v.startswith("http://localhost"):
            raise ValueError("LLM_BASE_URL https:// ile başlamalı")
        return v

    @property
    def llm_ayarli(self) -> bool:
        return bool(self.llm_api_key.get_secret_value() and self.llm_model_guclu and self.llm_base_url)

    @property
    def llm_ucuz_ayri(self) -> bool:
        """Ucuz roller ayrı sağlayıcıya mı gidiyor? (adres ve anahtar ikisi de dolu olmalı)"""
        return bool(self.llm_ucuz_base_url and self.llm_ucuz_api_key.get_secret_value())

    @property
    def cors_listesi(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def ayarlar() -> Ayarlar:
    return Ayarlar()
