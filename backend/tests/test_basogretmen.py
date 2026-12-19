"""Başöğretmen döngüsü: senaryolu sahte sağlayıcıyla uçtan uca."""
import asyncio
import json

import httpx
import pytest

from app.basogretmen import EN_COK_DUZELTME, Basogretmen
from app.llm import LLMHatasi
from app.modeller import Soru
from tests.sahte import Olaylar, govde, istemci, json_mesaj, mesaj

S1 = Soru(id=1, metin="Türkiye'nin başkenti neresidir?",
          siklar={"A": "İzmir", "B": "Ankara", "C": "Bursa", "D": "Konya"}, anahtar="B")
S2 = Soru(id=2, metin="Hangisi bir memelidir?",
          siklar={"A": "Yunus", "B": "Köpekbalığı", "C": "Yarasa", "D": "Kurbağa"}, anahtar="A")
S2_YENI_SIKLAR = {"A": "Yunus", "B": "Köpekbalığı", "C": "Serçe", "D": "Kurbağa"}


def arac_cagrisi(i, ad, **args):
    return {"id": f"c{i}", "type": "function", "function": {"name": ad, "arguments": json.dumps(args, ensure_ascii=False)}}


class SahteSaglayici:
    """Sistem mesajına göre hangi agent'ın çağırdığını anlar; Başöğretmen'e senaryo oynatır."""

    def __init__(self, senaryo, sinif_hata=False):
        self.senaryo = list(senaryo)
        self.basogretmen_istekleri = []
        self.sayac = {}
        self.sinif_hata = sinif_hata

    def __call__(self, istek):
        g = govde(istek)
        sistem = g["messages"][0]["content"]
        kullanici = g["messages"][1]["content"]
        if sistem.startswith("Sen Başöğretmen"):
            self.basogretmen_istekleri.append(g)
            adim = self.senaryo.pop(0)
            return adim if isinstance(adim, httpx.Response) else mesaj(None, tool_calls=adim)
        ad = next((a for a in ("Zeki", "Karşıt", "Mal", "sınıftaki") if sistem.startswith(f"Sen {a}") or sistem.startswith(f"Sen bir {a}")), "?")
        self.sayac[ad] = self.sayac.get(ad, 0) + 1
        if sistem.startswith("Sen Zeki"):
            cevap = "A" if "memeli" in kullanici else "B"
            return json_mesaj({"cevap": cevap, "gerekce": "Bildiğim için.", "emin": 0.9})
        if sistem.startswith("Sen Karşıt"):
            if "Yarasa" in kullanici:
                return json_mesaj({"ikinci_dogrular": [{"sik": "C", "savunma": "Yarasa da memelidir.", "guc": "guclu"}],
                                   "belirsizlik": None, "anahtar_dogru": True})
            return json_mesaj({"ikinci_dogrular": [], "belirsizlik": None, "anahtar_dogru": True})
        if sistem.startswith("Sen Mal"):
            return json_mesaj({"cevap": "D", "gerekce": "Kısa görünüyor."})
        if sistem.startswith("Sen bir sınıftaki"):
            if self.sinif_hata:
                return httpx.Response(401)
            ids = [int(x.split(":")[0]) for x in kullanici.split("Soru ")[1:]]
            guclu = "çalışkan" in sistem
            cevaplar = []
            for i in ids:
                if i == 1:
                    cevaplar.append({"soru": 1, "cevap": "B"})
                else:  # orijinal 2. soruda güçlüler A/C'ye bölünür; düzeltilmişte A
                    cevaplar.append({"soru": 2, "cevap": "C" if (guclu and "Yarasa" in kullanici and "Ogrenci-1" in sistem) else "A"})
            return json_mesaj({"cevaplar": cevaplar})
        raise AssertionError(f"Beklenmeyen istek: {sistem[:60]}")


def calistir(saglayici, **kw):
    olaylar = Olaylar()

    async def ic():
        llm = istemci(saglayici, max_paralel_cagri=4)
        try:
            return await Basogretmen("sinav-1", [S1, S2], llm, olaylar, mevcut=4, **kw).calistir()
        finally:
            await llm.kapat()

    return asyncio.run(ic()), olaylar


MUTLU_SENARYO = [
    [arac_cagrisi(1, "saglam_say", soru_id=1, gerekce="Tüm avcılar ve sınıf uyumlu."),
     arac_cagrisi(2, "isaretle", soru_id=2, sebepler=["iki_cevapli"], gerekce="Karşıt C'yi savundu.")],
    [arac_cagrisi(3, "soruyu_duzelt", soru_id=2, siklar=S2_YENI_SIKLAR, aciklama="Yarasa yerine serçe kondu.")],
    [arac_cagrisi(4, "tekrar_test_et", soru_id=2, avcilar=["Karsit"], gerekce="İki cevaplılık gitti mi?")],
    [arac_cagrisi(5, "bitir", ozet="2. soru düzeltildi, sınav hazır.")],
]


def test_mutlu_yol_isaretle_duzelt_tekrar_test_rapor():
    sag = SahteSaglayici(MUTLU_SENARYO)
    rapor, olaylar = calistir(sag)

    tipler = [o["tip"] for o in olaylar]
    assert tipler[0] == "basladi"
    assert len(olaylar[0]["ogrenciler"]) == 3 + 4
    assert "duzeltildi" in tipler and tipler.count("istatistik") == 2
    assert any(o["tip"] == "karar" and o["arac"] == "isaretle" for o in olaylar)
    s2_durumlar = [o["durum"] for o in olaylar if o["tip"] == "soru_durumu" and o["soru"] == 2]
    assert s2_durumlar == ["bekliyor", "supheli", "duzeltiliyor", "saglam"]
    assert next(o for o in olaylar if o["tip"] == "soru_durumu" and o["durum"] == "supheli")["sebepler"] == ["iki_cevapli"]

    # Ortalama satırı koddan (gerçek 1. ve 2. tur), ardından Başöğretmen'in özeti.
    t1, t2 = (f"{t.ortalama:.1f}".replace(".", ",") for t in rapor.turlar)
    assert rapor.ozet == (f"Tahmini sınıf ortalaması: düzeltmeden önce {t1}, düzeltmeden sonra {t2}.\n"
                          "2. soru düzeltildi, sınav hazır.")
    assert [t.tur for t in rapor.turlar] == [1, 2]
    r2 = next(s for s in rapor.sorular if s.id == 2)
    assert r2.durum == "saglam" and r2.duzeltme.yeni.siklar["C"] == "Serçe" and r2.duzeltme.tekrar_test == "temiz"
    assert any(b.kim == "Karsit" and b.sebep == "iki_cevapli" for b in r2.bulgular)
    assert next(s for s in rapor.sorular if s.id == 1).duzeltme is None
    assert rapor.turlar[1].ortalama == 100.0  # düzeltmeden sonra herkes iki soruyu da doğru yaptı

    # Tekrar testte yalnız Karşıt + sınıf çalıştı: Zeki/Mal sayısı tarama turundaki kadar kaldı.
    assert sag.sayac["Zeki"] == 2 and sag.sayac["Karşıt"] == 3
    # Mal: 1. soruda Ankara/İzmir… net ipucu yok → LLM; tekrar testte Mal çağrılmadı.
    assert sag.sayac.get("Mal", 0) <= 2
    assert sag.sayac["sınıftaki"] == 4 + 4  # tarama (4 öğrenci) + tekrar test (4 öğrenci)
    # Başöğretmen'e ilk mesajda bulgular ve istatistik verildi.
    ilk = json.loads(sag.basogretmen_istekleri[0]["messages"][1]["content"])
    assert ilk["sorular"][1]["avcilar"][1]["bulgular"][0].startswith("iki_cevapli")
    assert "p" in ilk["sorular"][0]["istatistik"]


def test_korumalar_isaretsizi_duzeltemez_hak_siniri_ve_test_zorunlu():
    senaryo = [
        [arac_cagrisi(1, "soruyu_duzelt", soru_id=1, anahtar="A", aciklama="deneme")],  # işaretsiz → red
        [arac_cagrisi(2, "isaretle", soru_id=2, sebepler=["iki_cevapli", "uydurma"], gerekce="x"),
         arac_cagrisi(3, "soruyu_duzelt", soru_id=2, metin="Hangisi bir memelidir? (bir tane)", aciklama="1"),
         arac_cagrisi(4, "soruyu_duzelt", soru_id=2, metin="tekrar", aciklama="test yok")],  # test edilmeden → red
        [arac_cagrisi(5, "bitir", ozet="erken")],  # kararsız soru varken bitir → kabul edilmez
        [arac_cagrisi(6, "saglam_say", soru_id=1, gerekce="ok")],
    ] + [httpx.Response(500)] * 10  # sonra LLM çöker → kural kapanışı
    sag = SahteSaglayici(senaryo)
    rapor, olaylar = calistir(sag)
    istekler = sag.basogretmen_istekleri
    arac_cevaplari = [json.loads(m["content"]) for m in istekler[1]["messages"] if m["role"] == "tool"]
    assert "hata" in arac_cevaplari[0]  # işaretsiz soru düzeltilemedi
    arac_cevaplari = [json.loads(m["content"]) for m in istekler[2]["messages"] if m["role"] == "tool"][1:]
    assert arac_cevaplari[0] == {"tamam": True, "durum": "supheli"}
    assert "hata" in arac_cevaplari[2]  # test edilmeden ikinci düzeltme yok
    assert "karara bağlanmalı" in istekler[3]["messages"][-1]["content"]

    # LLM çöktü → hata olayı, test bekleyen düzeltme kodla test edildi, rapor yine üretildi.
    assert any(o["tip"] == "hata" and "Başöğretmen" in o["mesaj"] for o in olaylar)
    r2 = next(s for s in rapor.sorular if s.id == 2)
    assert r2.duzeltme is not None and r2.duzeltme.tekrar_test is not None
    assert r2.durum in ("saglam", "supheli")
    assert next(s for s in rapor.sorular if s.id == 1).durum == "saglam"
    assert rapor.ozet.startswith("Tahmini sınıf ortalaması:")  # LLM özeti yok → kod özeti
    assert "Düzeltilen sorular: 2." in rapor.ozet


def test_duzeltme_hakki_siniri():
    adimlar = [[arac_cagrisi(0, "isaretle", soru_id=2, sebepler=["iki_cevapli"], gerekce="x")]]
    for i in range(EN_COK_DUZELTME + 1):
        adimlar.append([arac_cagrisi(10 + i, "soruyu_duzelt", soru_id=2, metin=f"Hangisi memelidir? v{i}", aciklama=str(i))])
        adimlar.append([arac_cagrisi(20 + i, "tekrar_test_et", soru_id=2, avcilar=["Karsit"], gerekce="t")])
    adimlar.append([arac_cagrisi(99, "saglam_say", soru_id=1, gerekce="ok"),
                    arac_cagrisi(98, "bitir", ozet="son")])
    sag = SahteSaglayici(adimlar)
    rapor, olaylar = calistir(sag)
    assert sum(1 for o in olaylar if o["tip"] == "duzeltildi") == EN_COK_DUZELTME
    r2 = next(s for s in rapor.sorular if s.id == 2)
    assert r2.durum == "supheli"  # yarasa hâlâ şıklarda → Karşıt itiraz ediyor
    assert r2.duzeltme.tekrar_test.startswith("sorun sürüyor")


def test_sinif_tamamen_cokerse_sahte_rapor_uretilmez():
    sag = SahteSaglayici([], sinif_hata=True)
    with pytest.raises(LLMHatasi, match="hiçbir öğrenci"):
        calistir(sag)
    assert sag.basogretmen_istekleri == []  # Başöğretmen boş veriyle çağrılmadı
