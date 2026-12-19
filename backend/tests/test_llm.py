"""LLM istemcisi testleri: gerçek ağ yok, httpx.MockTransport ile sahte sağlayıcı."""
import asyncio
import json

import httpx
import pytest
from pydantic import BaseModel

from app.config import Ayarlar
from app.llm import JSONHatasi, LLMHatasi, LLMIstemcisi, _json_ayikla


def _ayar(**kw) -> Ayarlar:
    temel = dict(llm_api_key="test-anahtar", llm_model_guclu="guclu-m", llm_model_ucuz="ucuz-m",
                 llm_base_url="https://sahte/v1", max_paralel_cagri=2)
    temel.update(kw)
    return Ayarlar(_env_file=None, **temel)


def _cevap(icerik: str) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"role": "assistant", "content": icerik}}]})


def _istemci(isleyici, **kw) -> LLMIstemcisi:
    return LLMIstemcisi(_ayar(**kw), transport=httpx.MockTransport(isleyici), taban_bekleme=0.01)


class Cevap(BaseModel):
    cevap: str
    gerekce: str


def test_json_ayikla_bicimler():
    assert _json_ayikla('{"a": 1}') == {"a": 1}
    assert _json_ayikla('Tabii:\n```json\n{"a": 2}\n```') == {"a": 2}
    assert _json_ayikla('önce metin {"a": 3} sonra metin') == {"a": 3}
    with pytest.raises(ValueError):
        _json_ayikla("json yok")


def test_429_sonra_basari_ve_istek_bicimi():
    gelen = []

    def isleyici(istek: httpx.Request):
        gelen.append(istek)
        if len(gelen) < 3:
            return httpx.Response(429, headers={"retry-after": "0"})
        return _cevap('{"cevap": "B", "gerekce": "x"}')

    async def calis():
        c = _istemci(isleyici)
        try:
            return await c.json_cagir("sistem", "soru", Cevap, sinif="ucuz")
        finally:
            await c.kapat()

    sonuc = asyncio.run(calis())
    assert sonuc.cevap == "B" and len(gelen) == 3
    govde = json.loads(gelen[-1].content)
    assert govde["model"] == "ucuz-m"
    assert govde["response_format"] == {"type": "json_object"}
    assert gelen[-1].headers["authorization"] == "Bearer test-anahtar"
    assert gelen[-1].url.path == "/v1/chat/completions"


def test_401_tekrar_denemez():
    sayac = 0

    def isleyici(istek):
        nonlocal sayac
        sayac += 1
        return httpx.Response(401, text="yetkisiz")

    async def calis():
        c = _istemci(isleyici)
        try:
            await c.sohbet([{"role": "user", "content": "x"}])
        finally:
            await c.kapat()

    with pytest.raises(LLMHatasi, match="HTTP 401"):
        asyncio.run(calis())
    assert sayac == 1


def test_surekli_429_sonunda_hata():
    async def calis():
        c = LLMIstemcisi(_ayar(), transport=httpx.MockTransport(lambda r: httpx.Response(429)),
                         en_cok_deneme=3, taban_bekleme=0.001)
        try:
            await c.sohbet([{"role": "user", "content": "x"}])
        finally:
            await c.kapat()

    with pytest.raises(LLMHatasi, match="3 denemeden"):
        asyncio.run(calis())


def test_bozuk_json_bir_kez_yeniden_dener():
    gelen = []

    def isleyici(istek):
        gelen.append(json.loads(istek.content))
        return _cevap("bozuk" if len(gelen) == 1 else '{"cevap": "C", "gerekce": "y"}')

    async def calis():
        c = _istemci(isleyici)
        try:
            return await c.json_cagir("s", "k", Cevap)
        finally:
            await c.kapat()

    assert asyncio.run(calis()).cevap == "C"
    assert len(gelen) == 2
    # İkinci istekte hata modele geri bildirilmiş olmalı.
    assert "geçersizdi" in gelen[1]["messages"][-1]["content"]


def test_iki_kez_sema_disi_json_hata_verir():
    async def calis():
        c = _istemci(lambda r: _cevap('{"cevap": "A"}'))  # gerekce eksik
        try:
            await c.json_cagir("s", "k", Cevap)
        finally:
            await c.kapat()

    with pytest.raises(JSONHatasi):
        asyncio.run(calis())


def test_paralel_sinir_asilmaz():
    anlik = en_cok = 0

    async def isleyici(istek):
        nonlocal anlik, en_cok
        anlik += 1
        en_cok = max(en_cok, anlik)
        await asyncio.sleep(0.02)
        anlik -= 1
        return _cevap('{"cevap": "A", "gerekce": "z"}')

    async def calis():
        c = _istemci(isleyici, max_paralel_cagri=2)
        try:
            await asyncio.gather(*[c.json_cagir("s", str(i), Cevap) for i in range(8)])
        finally:
            await c.kapat()

    asyncio.run(calis())
    assert en_cok == 2


def test_anahtarsiz_cagri_reddedilir():
    async def calis():
        c = _istemci(lambda r: _cevap("{}"), llm_api_key="")
        try:
            await c.sohbet([{"role": "user", "content": "x"}])
        finally:
            await c.kapat()

    with pytest.raises(LLMHatasi, match="ayarlı değil"):
        asyncio.run(calis())


def test_bos_base_url_cagri_yapmaz():
    """Adres boşsa anahtar hiçbir sağlayıcıya gönderilmez (varsayılan adres yok)."""
    a = _ayar(llm_base_url="")
    assert a.llm_base_url == "" and not a.llm_ayarli
    istekler = []

    async def calis():
        c = LLMIstemcisi(a, transport=httpx.MockTransport(lambda r: istekler.append(r) or _cevap("{}")))
        try:
            with pytest.raises(LLMHatasi, match="LLM_BASE_URL"):
                await c.sohbet([{"role": "user", "content": "x"}])
            assert await c.modelleri_listele() is None
        finally:
            await c.kapat()

    asyncio.run(calis())
    assert istekler == []


def test_base_url_https_olmali():
    with pytest.raises(ValueError):
        _ayar(llm_base_url="http://kotu.example.com/v1")


def test_bakiye_yok_429_tekrar_denenmez():
    sayac = 0

    def isleyici(istek):
        nonlocal sayac
        sayac += 1
        return httpx.Response(429, text='{"error":{"code":"1113","message":"Insufficient balance or no resource package. Please recharge."}}')

    async def calis():
        c = _istemci(isleyici)
        try:
            await c.sohbet([{"role": "user", "content": "x"}])
        finally:
            await c.kapat()

    with pytest.raises(LLMHatasi, match="bakiye"):
        asyncio.run(calis())
    assert sayac == 1


# ---------- rol başına sağlayıcı (LLM_UCUZ_*) ----------

def _cagri_kaydi():
    gelen = []

    def isleyici(istek: httpx.Request):
        gelen.append((str(istek.url), istek.headers["authorization"], json.loads(istek.content)))
        return _cevap('{"cevap": "A", "gerekce": "x"}')
    return gelen, isleyici


def _iki_cagri(c: LLMIstemcisi):
    async def calis():
        try:
            await c.sohbet([{"role": "user", "content": "g"}], sinif="guclu")
            await c.sohbet([{"role": "user", "content": "u"}], sinif="ucuz", json_modu=True)
        finally:
            await c.kapat()
    asyncio.run(calis())


def test_ucuz_ayari_bossa_her_sey_ana_saglayiciya():
    gelen, isleyici = _cagri_kaydi()
    _iki_cagri(_istemci(isleyici))
    assert [u for u, _, _ in gelen] == ["https://sahte/v1/chat/completions"] * 2
    assert all(k == "Bearer test-anahtar" for _, k, _ in gelen)
    assert [g["model"] for _, _, g in gelen] == ["guclu-m", "ucuz-m"]


def test_ucuz_ayari_doluysa_ucuz_roller_ayri_saglayiciya():
    gelen, isleyici = _cagri_kaydi()
    _iki_cagri(_istemci(isleyici, llm_ucuz_base_url="https://ikinci/v1",
                        llm_ucuz_api_key="ucuz-anahtar", llm_ucuz_json_modu=False))
    (u1, k1, g1), (u2, k2, g2) = gelen
    assert (u1, k1, g1["model"]) == ("https://sahte/v1/chat/completions", "Bearer test-anahtar", "guclu-m")
    assert (u2, k2, g2["model"]) == ("https://ikinci/v1/chat/completions", "Bearer ucuz-anahtar", "ucuz-m")
    assert "response_format" not in g2  # ucuz sağlayıcıda JSON modu kapatıldı


def test_yarim_ucuz_ayari_ana_anahtari_baska_adrese_gondermez():
    gelen, isleyici = _cagri_kaydi()
    _iki_cagri(_istemci(isleyici, llm_ucuz_base_url="https://ikinci/v1"))  # anahtar yok
    assert all(u.startswith("https://sahte/") for u, _, _ in gelen)


def test_bos_ucuz_env_satirlari_ayarlari_bozmaz(tmp_path):
    env = tmp_path / ".env"
    env.write_text("LLM_UCUZ_BASE_URL=\nLLM_UCUZ_API_KEY=\nLLM_UCUZ_JSON_MODU=\n", encoding="utf-8")
    a = Ayarlar(_env_file=env)
    assert a.llm_ucuz_json_modu is None and not a.llm_ucuz_ayri


def test_temperature_reddedilirse_cikarip_tekrarlar_ve_hatirlar():
    """Claude 5.5 (OpenAI uyumlu uç): `temperature` is deprecated → 400. Bir kez öğrenilir."""
    gelen = []

    def isleyici(istek: httpx.Request):
        g = json.loads(istek.content)
        gelen.append(g)
        if "temperature" in g:
            return httpx.Response(400, json={"error": {"message": "`temperature` is deprecated for this model."}})
        return _cevap('{"cevap": "A", "gerekce": "x"}')

    async def calis():
        c = _istemci(isleyici)
        try:
            await c.sohbet([{"role": "user", "content": "1"}], sicaklik=0.5)
            await c.sohbet([{"role": "user", "content": "2"}], sicaklik=0.5)
        finally:
            await c.kapat()
    asyncio.run(calis())
    assert ["temperature" in g for g in gelen] == [True, False, False]
