"""Kalıcılık bağlantısı: sınav/çalışma yazılıyor mu, bellekten silinince veritabanından geri geliyor mu.

Gerçek PostgreSQL yerine kalici modülünün fonksiyonları bellek içi sahte bir tabloyla değiştirilir;
SQL'in kendisi sunucuda (/api/health → veritabani: true) doğrulanır.
"""
import pytest
from fastapi.testclient import TestClient

from app import kalici
from app import llm as llm_modulu
from app.depo import depo
from app.main import app
from tests.sahte import istemci
from tests.test_api import SINAV, sse_oku
from tests.test_basogretmen import MUTLU_SENARYO, SahteSaglayici


@pytest.fixture
def sahte_db(monkeypatch):
    tablo = {"sinav": {}, "calisma": {}}

    async def sinav_yaz(sid, baslik, sorular):
        tablo["sinav"].setdefault(sid, {"id": sid, "baslik": baslik, "sorular": sorular, "son_calisma_id": None})

    async def calisma_yaz(cid, sid, durum, olaylar, rapor, mesaj):
        tablo["calisma"][cid] = {"id": cid, "sinav_id": sid, "durum": durum, "olaylar": list(olaylar),
                                 "rapor": rapor, "mesaj": mesaj}
        tablo["sinav"][sid]["son_calisma_id"] = cid

    async def sinav_oku(sid):
        return tablo["sinav"].get(sid)

    async def calisma_oku(cid):
        return tablo["calisma"].get(cid)

    for ad, f in [("sinav_yaz", sinav_yaz), ("calisma_yaz", calisma_yaz),
                  ("sinav_oku", sinav_oku), ("calisma_oku", calisma_oku)]:
        monkeypatch.setattr(kalici, ad, f)
    monkeypatch.setattr(kalici, "acik_mi", lambda: True)
    return tablo


@pytest.fixture
def kur(sahte_db):
    eski = llm_modulu._istemci
    depo.sinavlar.clear()
    depo.calismalar.clear()
    llm_modulu._istemci = istemci(SahteSaglayici(MUTLU_SENARYO), max_paralel_cagri=4)
    with TestClient(app) as c:
        yield c, sahte_db
    llm_modulu._istemci = eski
    depo.sinavlar.clear()
    depo.calismalar.clear()


def test_yeniden_baslatmadan_sonra_rapor_veritabanindan_gelir(kur):
    c, tablo = kur
    sid = c.post("/api/sinav", json=SINAV).json()["sinav_id"]
    assert sid in tablo["sinav"]

    cid = c.post(f"/api/sinav/{sid}/calistir").json()["calisma_id"]
    olaylar, _ = sse_oku(c, cid)
    assert olaylar[-1]["tip"] == "bitti"
    rapor = c.get(f"/api/calisma/{cid}/rapor").json()
    assert tablo["calisma"][cid]["durum"] == "bitti"
    assert tablo["calisma"][cid]["rapor"] == rapor

    # Süreç yeniden başladı: bellek boş, veritabanı dolu.
    depo.sinavlar.clear()
    depo.calismalar.clear()

    s = c.get(f"/api/sinav/{sid}").json()
    assert s["son_calisma_id"] == cid
    assert s["son_rapor"] == rapor
    assert c.get(f"/api/calisma/{cid}/rapor").json() == rapor
    assert sse_oku(c, cid)[0] == olaylar  # akış kayıttan baştan oynar


def test_veritabaninda_da_yoksa_404(kur):
    c, _ = kur
    assert c.get("/api/sinav/yok").status_code == 404
    assert c.get("/api/calisma/yok/rapor").status_code == 404


@pytest.mark.anyio
async def test_baglanti_yoksa_bellek_ici_devam():
    await kalici.baslat("postgresql://prova:yanlis@127.0.0.1:1/prova")
    assert not kalici.acik_mi()
    await kalici.baslat("")
    assert not kalici.acik_mi()
