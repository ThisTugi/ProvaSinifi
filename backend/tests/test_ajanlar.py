import asyncio
import json

import httpx
import pytest

from app.ajanlar import kayit, sinif
from app.ajanlar.karsit import karsit
from app.ajanlar.mal import mal
from app.ajanlar.zeki import zeki
from app.modeller import Soru
from tests.sahte import Olaylar, govde, istemci, json_mesaj, mesaj

DENKLEM = Soru(id=1, metin="2x + 3 = 11 ise x kaçtır?", siklar={"A": "3", "B": "5", "C": "4", "D": "7"}, anahtar="B")
IPUCU = Soru(id=2, metin="Fotosentez sırasında bitkiler hangi gazı atmosfere verir?",
             siklar={"A": "Azot", "B": "Oksijen gazını fotosentez sonucunda atmosfere verirler",
                     "C": "Karbondioksit", "D": "Her zaman helyum"}, anahtar="B")
DUZ = Soru(id=3, metin="Türkiye'nin başkenti neresidir?",
           siklar={"A": "İzmir", "B": "Ankara", "C": "Bursa", "D": "Konya"}, anahtar="B")


def calistir(coro_fabrikasi, isleyici, **kw):
    async def ic():
        llm = istemci(isleyici, **kw)
        try:
            return await coro_fabrikasi(llm)
        finally:
            await llm.kapat()
    return asyncio.run(ic())


def test_zeki_arac_kullanir_ve_yanlis_anahtari_yakalar():
    istekler = []

    def isleyici(istek):
        istekler.append(govde(istek))
        if len(istekler) == 1:
            return mesaj(None, tool_calls=[{"id": "c1", "type": "function",
                                            "function": {"name": "hesapla", "arguments": json.dumps({"ifade": "2*x+3=11"})}}])
        return json_mesaj({"cevap": "C", "gerekce": "x = 4 bulunur.", "emin": 0.95})

    olaylar = Olaylar()
    s = calistir(lambda llm: zeki(DENKLEM, llm, olaylar), isleyici)
    assert s.cevap == "C"
    assert [b.sebep for b in s.bulgular] == ["yanlis_anahtar"]
    assert istekler[0]["tools"][0]["function"]["name"] == "hesapla"
    arac_mesaji = istekler[1]["messages"][-1]
    assert arac_mesaji["role"] == "tool" and "x: 4" in arac_mesaji["content"]
    assert "anahtar" not in istekler[0]["messages"][1]["content"].lower()  # Zeki anahtarı görmez
    assert olaylar == [{"tip": "ogrenci_cevapladi", "ogrenci": "Zeki", "soru": 1, "cevap": "C", "gerekce": "x = 4 bulunur."}]


def test_zeki_son_adimda_da_arac_tanimi_gonderir_ve_cevap_ister():
    """Groq: geçmişte araç çağrısı varken araçsız istek → model araç çağırınca HTTP 400. Araç hep gönderilmeli."""
    from app.ajanlar.zeki import EN_COK_ADIM
    istekler = []

    def isleyici(istek):
        istekler.append(govde(istek))
        if len(istekler) <= EN_COK_ADIM:
            return mesaj(None, tool_calls=[{"id": f"c{len(istekler)}", "type": "function",
                                            "function": {"name": "hesapla", "arguments": json.dumps({"ifade": "1+1"})}}])
        return json_mesaj({"cevap": "C", "gerekce": "x = 4.", "emin": 0.9})

    s = calistir(lambda llm: zeki(DENKLEM, llm), isleyici)
    assert s.cevap == "C" and len(istekler) == EN_COK_ADIM + 1
    assert all(i.get("tools") for i in istekler)
    assert "araç kullanmadan" in istekler[-1]["messages"][-1]["content"]


def test_zeki_anahtarla_ayniysa_bulgu_yok():
    s = calistir(lambda llm: zeki(DUZ, llm), lambda r: json_mesaj({"cevap": "B", "gerekce": "Ankara.", "emin": 1}))
    assert s.cevap == "B" and s.bulgular == []


def test_karsit_guclu_itiraz_iki_cevapli_zayif_yok_sayilir():
    cevap = {"ikinci_dogrular": [{"sik": "D", "savunma": "Bağlama göre D de olur.", "guc": "guclu"},
                                 {"sik": "A", "savunma": "Zorlama.", "guc": "zayif"}],
             "belirsizlik": None, "anahtar_dogru": True}
    istekler = []

    def isleyici(istek):
        istekler.append(govde(istek))
        return json_mesaj(cevap)

    s = calistir(lambda llm: karsit(DUZ, llm), isleyici)
    assert [b.sebep for b in s.bulgular] == ["iki_cevapli"]
    assert s.cevap == "D"
    assert "Hocanın anahtarı: B" in istekler[0]["messages"][1]["content"]


def test_karsit_itirazsiz_soru_temiz():
    s = calistir(lambda llm: karsit(DUZ, llm),
                 lambda r: json_mesaj({"ikinci_dogrular": [], "belirsizlik": None, "anahtar_dogru": True}))
    assert s.bulgular == [] and s.cevap == "B"


def test_mal_net_ipucunda_llm_cagirmaz_ve_ipucunu_yakalar():
    def isleyici(istek):
        raise AssertionError("Net ipucunda LLM çağrılmamalı")

    s = calistir(lambda llm: mal(IPUCU, llm), isleyici)
    assert s.cevap == "B" and s.ek["yontem"] == "kod"
    assert [b.sebep for b in s.bulgular] == ["ipucu_veriyor"]


def test_mal_belirsizde_ucuz_llm_kullanir():
    istekler = []

    def isleyici(istek):
        istekler.append(govde(istek))
        return json_mesaj({"cevap": "C", "gerekce": "Kulağa tanıdık geliyor."})

    s = calistir(lambda llm: mal(DUZ, llm), isleyici)
    assert s.cevap == "C" and s.ek["yontem"] == "llm" and s.bulgular == []
    assert istekler[0]["model"] == "ucuz-m"


def test_mal_llm_hata_verirse_rastgele_degil_kod_yedegi():
    s = calistir(lambda llm: mal(DUZ, llm), lambda r: httpx.Response(401))
    assert s.ek["yontem"] == "kod-yedek"
    # Puanlar eşitse en uzun şık seçilir (belirlenimci).
    assert s.cevap == max(DUZ.siklar, key=lambda k: len(DUZ.siklar[k]))


def test_seviye_dagilimi():
    assert sinif.seviye_dagilimi(10).count("guclu") == 2
    assert sinif.seviye_dagilimi(10).count("zayif") == 3
    for n in range(sinif.EN_AZ_MEVCUT, sinif.EN_COK_MEVCUT + 1):
        d = sinif.seviye_dagilimi(n)
        assert len(d) == n and d.count("guclu") >= 2 and d.count("zayif") >= 2
    with pytest.raises(ValueError):
        sinif.seviye_dagilimi(3)
    with pytest.raises(ValueError):
        sinif.seviye_dagilimi(21)


def test_sinif_ogrenci_basina_tek_cagri_eksik_ve_hatali_cevaplar():
    sistemler = []

    def isleyici(istek):
        g = govde(istek)
        sistemler.append(g["messages"][0]["content"])
        if sinif.ogrenci_profili(3)["isim"] in g["messages"][0]["content"]:  # 4. öğrenci
            return httpx.Response(401)
        return json_mesaj({"cevaplar": [{"soru": 1, "cevap": "C", "gerekce": "x=4"},
                                        {"soru": 3, "cevap": "Z", "gerekce": "?"}]})

    olaylar = Olaylar()
    sonuc = calistir(lambda llm: sinif.sinifi_calistir([DENKLEM, DUZ], llm, mevcut=4, yayinci=olaylar), isleyici)
    assert len(sonuc) == 4 and len(sistemler) == 4
    assert len(set(sistemler)) == 4  # her öğrencinin talimatı farklı
    tamam = [o for o in sonuc if o.hata is None]
    assert len(tamam) == 3
    assert all(o.cevaplar == {1: "C", 3: None} for o in tamam)  # Z geçersiz → None
    assert [o.seviye for o in sonuc] == ["guclu", "guclu", "zayif", "zayif"]
    assert next(o for o in sonuc if o.ad == "Ogrenci-4").hata
    assert all("anahtar" not in s.lower() for s in sistemler)
    assert sum(1 for o in olaylar if o["tip"] == "ogrenci_cevapladi") == 6


def test_kayit_secili_avcilar_ve_hata_olayi():
    def isleyici(istek):
        g = govde(istek)
        if "Karşıt" in g["messages"][0]["content"]:
            return httpx.Response(400, text="bozuk istek")
        return json_mesaj({"cevap": "B", "gerekce": "Ankara.", "emin": 1})

    olaylar = Olaylar()
    sonuc = calistir(lambda llm: kayit.avcilari_calistir(DUZ, llm, ["Zeki", "Karsit"], olaylar), isleyici)
    assert [s.kim for s in sonuc] == ["Zeki"]
    assert any(o["tip"] == "hata" and o["mesaj"].startswith("Karsit") for o in olaylar)
    with pytest.raises(ValueError):
        calistir(lambda llm: kayit.avcilari_calistir(DUZ, llm, ["Yok"]), isleyici)
    assert [a["ad"] for a in kayit.avci_listesi()] == ["Zeki", "Karsit", "Mal"]


def test_ogrenciler_benzersiz_ve_her_sinifta_itirazci_var():
    for n in range(sinif.EN_AZ_MEVCUT, sinif.EN_COK_MEVCUT + 1):
        liste = sinif.ogrenci_listesi(n)
        assert len({o["isim"] for o in liste}) == n  # isimler benzersiz
        assert len({(o["isim"], o["kisilik"], o["ayrinti"]) for o in liste}) == n
        assert any(o["kisilik"] == "itirazci" for o in liste)
        assert all({"ad", "rol", "seviye", "isim", "kisilik", "kisilik_ad", "ayrinti"} <= o.keys() for o in liste)


def test_ogrenci_itirazi_olayda_ve_sonucta():
    def isleyici(istek):
        return json_mesaj({"cevaplar": [{"soru": 1, "cevap": "C", "gerekce": "x=4",
                                         "itiraz": "Hocam anahtar B ama x=4 çıkıyor."},
                                        {"soru": 3, "cevap": "B", "gerekce": "Ankara.", "itiraz": "  "}]})

    olaylar = Olaylar()
    sonuc = calistir(lambda llm: sinif.sinifi_calistir([DENKLEM, DUZ], llm, mevcut=4, yayinci=olaylar), isleyici)
    assert all(o.itirazlar == {1: "Hocam anahtar B ama x=4 çıkıyor."} for o in sonuc)  # boş itiraz yok sayılır
    assert all(o.isim and o.kisilik for o in sonuc)
    s1 = [o for o in olaylar if o["tip"] == "ogrenci_cevapladi" and o["soru"] == 1]
    s3 = [o for o in olaylar if o["tip"] == "ogrenci_cevapladi" and o["soru"] == 3]
    assert all(o["itiraz"].startswith("Hocam") for o in s1) and all("itiraz" not in o for o in s3)
    from app.basogretmen import Basogretmen
    itirazlar = Basogretmen._itirazlar(sonuc, 1)
    assert len(itirazlar) == 4 and sonuc[0].isim in itirazlar[0]
