"""Uç noktalar + SSE: gerçek FastAPI uygulaması, sahte LLM sağlayıcısı."""
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app import llm as llm_modulu
from app.depo import depo
from app.main import app
from tests.sahte import istemci
from tests.test_basogretmen import MUTLU_SENARYO, S1, S2, SahteSaglayici

SINAV = {"baslik": "Deneme", "sorular": [S1.model_dump(), S2.model_dump()]}


@pytest.fixture
def kur():
    eski = llm_modulu._istemci
    depo.sinavlar.clear()
    depo.calismalar.clear()

    def ayarla(saglayici, **kw):
        llm_modulu._istemci = istemci(saglayici, max_paralel_cagri=4, **kw)

    with TestClient(app) as c:
        yield c, ayarla
    llm_modulu._istemci = eski


def sse_oku(c, calisma_id, last_event_id=None):
    basliklar = {"Last-Event-ID": str(last_event_id)} if last_event_id is not None else {}
    olaylar, idler = [], []
    with c.stream("GET", f"/api/calisma/{calisma_id}/akis", headers=basliklar) as r:
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/event-stream")
        for satir in r.iter_lines():
            if satir.startswith("id: "):
                idler.append(int(satir[4:]))
            elif satir.startswith("data: "):
                olaylar.append(json.loads(satir[6:]))
    return olaylar, idler


def test_ornek_sinav_gecerli(kur):
    c, _ = kur
    r = c.get("/api/ornek-sinav")
    assert r.status_code == 200
    veri = r.json()
    assert len(veri["sorular"]) >= 5 and all(s["anahtar"] in s["siklar"] for s in veri["sorular"])
    # Örnek sınav doğrudan POST /api/sinav'a gönderilebilmeli.
    assert c.post("/api/sinav", json=veri).status_code == 200


def test_sinav_dogrulama(kur):
    c, _ = kur
    assert c.post("/api/sinav", json={"sorular": []}).status_code == 422
    kotu = {"sorular": [{"id": 1, "metin": "x", "siklar": {"A": "1", "B": "2"}, "anahtar": "C"}]}
    assert c.post("/api/sinav", json=kotu).status_code == 422
    cift = {"sorular": [S1.model_dump(), S1.model_dump()]}
    assert c.post("/api/sinav", json=cift).status_code == 422
    assert c.get("/api/sinav/yok").status_code == 404
    assert c.get("/api/calisma/yok/rapor").status_code == 404
    assert c.get("/api/calisma/yok/akis").status_code == 404


def test_calistir_istek_dogrulama(kur):
    c, ayarla = kur
    ayarla(SahteSaglayici([]))
    sid = c.post("/api/sinav", json=SINAV).json()["sinav_id"]
    assert c.post(f"/api/sinav/{sid}/calistir", json={"sinif_mevcudu": 3}).status_code == 422
    assert c.post(f"/api/sinav/{sid}/calistir", json={"avcilar": ["Yok"]}).status_code == 422
    assert c.post(f"/api/sinav/{sid}/calistir", json={"hedef_ortalama": [70, 50]}).status_code == 422


def test_llm_ayarsizsa_503(kur):
    c, ayarla = kur
    ayarla(SahteSaglayici([]), llm_api_key="")
    sid = c.post("/api/sinav", json=SINAV).json()["sinav_id"]
    assert c.post(f"/api/sinav/{sid}/calistir").status_code == 503


def test_uctan_uca_calistir_akis_rapor(kur):
    c, ayarla = kur
    ayarla(SahteSaglayici(MUTLU_SENARYO))
    sid = c.post("/api/sinav", json=SINAV).json()["sinav_id"]
    r = c.post(f"/api/sinav/{sid}/calistir", json={"sinif_mevcudu": 4, "hedef_ortalama": [50, 70]})
    assert r.status_code == 200
    cid = r.json()["calisma_id"]

    olaylar, idler = sse_oku(c, cid)
    assert idler == list(range(len(olaylar)))
    assert olaylar[0]["tip"] == "basladi" and len(olaylar[0]["sorular"]) == 2
    assert olaylar[-1] == {"tip": "bitti", "rapor_url": f"/api/calisma/{cid}/rapor"}
    assert {o["tip"] for o in olaylar} >= {"ogrenci_cevapladi", "karar", "soru_durumu", "duzeltildi", "istatistik"}

    rapor = c.get(f"/api/calisma/{cid}/rapor")
    assert rapor.status_code == 200
    rj = rapor.json()
    assert rj["sinav_id"] == sid and [t["tur"] for t in rj["turlar"]] == [1, 2]
    assert rj["turlar"][0]["aralik"] == list(rj["turlar"][0]["aralik"])  # JSON dizi
    s2 = next(s for s in rj["sorular"] if s["id"] == 2)
    assert s2["duzeltme"]["yeni"]["siklar"]["C"] == "Serçe"

    sinav = c.get(f"/api/sinav/{sid}").json()
    assert sinav["son_calisma_id"] == cid and sinav["son_rapor"]["ozet"] == rj["ozet"]

    # Yeniden bağlanan istemci Last-Event-ID'den sonrasını alır.
    son5, idler5 = sse_oku(c, cid, last_event_id=len(olaylar) - 3)
    assert idler5 == [len(olaylar) - 2, len(olaylar) - 1] and son5[-1]["tip"] == "bitti"


def test_hata_akisi_son_true_ile_kapanir(kur):
    c, ayarla = kur
    ayarla(lambda r: httpx.Response(401, text="yetkisiz"))  # her şey düşer
    sid = c.post("/api/sinav", json=SINAV).json()["sinav_id"]
    cid = c.post(f"/api/sinav/{sid}/calistir", json={"sinif_mevcudu": 4}).json()["calisma_id"]
    olaylar, _ = sse_oku(c, cid)
    assert olaylar[-1]["tip"] == "hata" and olaylar[-1]["son"] is True
    assert any(o["tip"] == "hata" and o["son"] is False for o in olaylar)
    assert "test-anahtar" not in json.dumps(olaylar)  # anahtar sızmaz
    r = c.get(f"/api/calisma/{cid}/rapor").json()
    assert r["durum"] == "hata" and r["mesaj"]


def test_es_zamanli_calisma_siniri(kur):
    c, ayarla = kur
    ayarla(SahteSaglayici([]))
    sid = c.post("/api/sinav", json=SINAV).json()["sinav_id"]
    s = depo.sinavlar[sid]
    for _ in range(2):  # varsayılan sınır 2: elle "süren" çalışma ekle
        depo.calisma_ekle(s)
    assert c.post(f"/api/sinav/{sid}/calistir").status_code == 429


# ---------- kayıt + tekrar oynatma ----------

def test_kaydet_ve_llm_siz_tekrar_oynat(kur, tmp_path, monkeypatch):
    from app.config import ayarlar
    c, ayarla = kur
    monkeypatch.setattr(ayarlar(), "kayit_klasoru", str(tmp_path))
    monkeypatch.setattr(ayarlar(), "otomatik_kayit_adi", "deneme")
    ayarla(SahteSaglayici(MUTLU_SENARYO))
    sid = c.post("/api/sinav", json=SINAV).json()["sinav_id"]
    cid = c.post(f"/api/sinav/{sid}/calistir", json={"sinif_mevcudu": 4}).json()["calisma_id"]
    gercek, _ = sse_oku(c, cid)
    gercek_rapor = c.get(f"/api/calisma/{cid}/rapor").json()

    liste = c.get("/api/kayitlar").json()
    assert [k["ad"] for k in liste] == ["deneme"] and liste[0]["soru_sayisi"] == 2

    # Oynatma sırasında LLM'e tek çağrı bile gitmemeli.
    def yasak(istek):
        raise AssertionError("tekrar oynatmada LLM çağrıldı")
    ayarla(yasak)
    r = c.post("/api/kayitlar/deneme/oynat?hiz=20")
    assert r.status_code == 200 and r.json()["tekrar_oynatma"] is True
    sid2, cid2 = r.json()["sinav_id"], r.json()["calisma_id"]
    assert sid2 != sid and cid2 != cid

    oynanan, idler = sse_oku(c, cid2)
    assert idler == list(range(len(oynanan)))
    assert oynanan[0]["tip"] == "basladi" and oynanan[0]["tekrar_oynatma"] is True
    assert [o["tip"] for o in oynanan] == [o["tip"] for o in gercek]
    assert oynanan[-1] == {"tip": "bitti", "rapor_url": f"/api/calisma/{cid2}/rapor"}
    rapor = c.get(f"/api/calisma/{cid2}/rapor").json()
    assert rapor["sinav_id"] == sid2 and rapor["tekrar_oynatma"] is True
    assert rapor["ozet"] == gercek_rapor["ozet"] and rapor["sorular"] == gercek_rapor["sorular"]
    assert c.get(f"/api/sinav/{sid2}").json()["son_calisma_id"] == cid2


def test_kayit_oynat_hatalari(kur, tmp_path, monkeypatch):
    from app.config import ayarlar
    c, _ = kur
    monkeypatch.setattr(ayarlar(), "kayit_klasoru", str(tmp_path))
    assert c.get("/api/kayitlar").json() == []
    assert c.post("/api/kayitlar/yok/oynat").status_code == 404
    assert c.post("/api/kayitlar/..%2F.env/oynat").status_code == 404
    assert c.post("/api/kayitlar/yok/oynat?hiz=100").status_code == 422
