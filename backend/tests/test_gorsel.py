"""Soru görseli: doğrulama, LLM mesajına ekleme, görsel eksikken uydurma koruması."""
import asyncio
import base64

import pytest
from pydantic import ValidationError

from app.ajanlar.karsit import karsit
from app.modeller import GORSEL_EN_COK, Soru, icerik
from tests.sahte import govde, istemci, json_mesaj

PNG = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\nsahte").decode()
TEMEL = {"id": 2, "metin": "Şekildeki üçgende x kaç derecedir?",
         "siklar": {"A": "50", "B": "60", "C": "70"}, "anahtar": "B"}


def test_gorsel_istege_bagli_ve_dogrulanir():
    assert Soru(**TEMEL).gorsel is None
    assert Soru(**TEMEL, gorsel="").gorsel is None
    assert Soru(**TEMEL, gorsel=PNG).gorsel == PNG
    for kotu in ["http://ornek/resim.png", "data:image/gif;base64,AAAA", "data:image/png;base64,<script>",
                 "data:image/png;base64," + "A" * GORSEL_EN_COK]:
        with pytest.raises(ValidationError):
            Soru(**TEMEL, gorsel=kotu)


def test_gorsel_eksik_tespiti():
    assert Soru(**TEMEL).gorsel_eksik
    assert not Soru(**TEMEL, gorsel=PNG).gorsel_eksik
    assert not Soru(**{**TEMEL, "metin": "2 + 2 kaçtır?"}).gorsel_eksik
    gorsele_dayanan = ["Aşağıdaki grafiğe göre fark kaçtır?", "Tabloya göre en çok satan hangisidir?",
                       "Şekle göre x kaçtır?", "Yukarıdaki şekilde ABC bir üçgendir.",
                       "Şekilde verilen dairenin alanı kaçtır?"]
    dayanmayan = ["KALEM kelimesinin harfleri A ve E yan yana olacak şekilde kaç farklı dizilir?",
                  "Bu şekilde devam eden dizinin onuncu terimi kaçtır?", "Ne şekilde çözülür?"]
    for m in gorsele_dayanan:
        assert Soru(**{**TEMEL, "metin": m}).gorsel_eksik, m
    for m in dayanmayan:
        assert not Soru(**{**TEMEL, "metin": m}).gorsel_eksik, m


def test_icerik_gorselsizde_duz_metin_gorsellide_parcali():
    duz, gorselli = Soru(**{**TEMEL, "id": 1}), Soru(**TEMEL, gorsel=PNG)
    assert icerik("metin", [duz]) == "metin"  # eski davranış birebir
    p = icerik("metin", [duz, gorselli])
    assert p[0] == {"type": "text", "text": "metin"}
    assert p[1] == {"type": "text", "text": "Soru 2 görseli:"}
    assert p[2] == {"type": "image_url", "image_url": {"url": PNG}}
    assert len(p) == 3
    assert "Soru 2 görseli" in gorselli.ogrenci_metni() and "görseli" not in duz.ogrenci_metni()


def test_gorsel_llm_istegine_gider():
    gonderilen = []

    def isleyici(istek):
        gonderilen.append(govde(istek))
        return json_mesaj({"ikinci_dogrular": [], "belirsizlik": None, "anahtar_dogru": True})

    asyncio.run(karsit(Soru(**TEMEL, gorsel=PNG), istemci(isleyici)))
    kullanici = gonderilen[0]["messages"][-1]["content"]
    assert isinstance(kullanici, list)
    assert {"type": "image_url", "image_url": {"url": PNG}} in kullanici


def test_gorsel_eksik_soru_uydurularak_duzeltilemez():
    from app.basogretmen import Basogretmen

    b = Basogretmen("s", [Soru(**TEMEL), Soru(**{**TEMEL, "id": 3, "metin": "2 + 2 kaçtır?"})],
                    llm=istemci(lambda r: json_mesaj({})))
    for k in b.kayit.values():
        k.durum = "supheli"
    red = asyncio.run(b._duzelt({"soru_id": 2, "metin": "Açıları 50 ve 60 olan üçgende x kaçtır?", "aciklama": "x"}))
    assert "hata" in red and "görsel" in red["hata"]
    assert b.kayit[2].guncel.metin == TEMEL["metin"]
    ok = asyncio.run(b._duzelt({"soru_id": 3, "anahtar": "A", "aciklama": "x"}))
    assert ok.get("tamam") is True


def test_duzeltme_gorseli_korur():
    from app.basogretmen import Basogretmen

    b = Basogretmen("s", [Soru(**TEMEL, gorsel=PNG)], llm=istemci(lambda r: json_mesaj({})))
    b.kayit[2].durum = "supheli"
    asyncio.run(b._duzelt({"soru_id": 2, "anahtar": "C", "aciklama": "şekle göre 70"}))
    assert b.kayit[2].guncel.anahtar == "C" and b.kayit[2].guncel.gorsel == PNG
