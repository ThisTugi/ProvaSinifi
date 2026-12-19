"""Sınıf simülasyonu: tek şablon × N öğrenci, her öğrenci tüm sınavı tek çağrıda çözer.

Seviye dağılımı oranla: %20 güçlü, %30 zayıf, kalan orta; uçlarda en az 2 kişi (ayırt edicilik
D = p(güçlü) − p(zayıf) için). Aynı modelin kopyaları aynı cevabı vermesin diye her öğrenci benzersizdir:
seviye (ne kadar bildiği) + kişilik (nasıl düşündüğü, nasıl yanıldığı; ör. itirazcı, aceleci, titiz)
+ isim ve kişisel ayrıntı. Seviye performansı belirler, kişilik hata biçimini.
Öğrenci bir soruda gerçekten sorun görürse `itiraz` yazar (itirazcı daha sık); Başöğretmen'e sinyal olur.
"""
from __future__ import annotations

import asyncio
import hashlib
import random
from typing import Literal

from pydantic import BaseModel

from ..llm import LLMHatasi, LLMIstemcisi
from ..modeller import OgrenciSonucu, Seviye, Soru, icerik
from .ortak import Yayinci, gecerli_sik, kisalt, yayinla

EN_AZ_MEVCUT, EN_COK_MEVCUT, VARSAYILAN_MEVCUT = 4, 20, 10

# ---------- bilgi durumu (kodla) ----------
# Model bildiğini "unutamıyor": "zayıfsın" demek yetmiyor, Temel öğrenci bile kolayca 100 alıyordu.
# Bu yüzden hangi soruyu bilip bilmediğine kod karar verir; model yalnız NASIL yanılacağını (kişiliğe göre) seçer.
BilgiDurumu = Literal["biliyor", "kismen", "bilmiyor", "sansli"]
# (biliyor, kısmen biliyor, bilmiyor) olasılıkları
BILGI_ORANLARI: dict[str, tuple[float, float, float]] = {
    "guclu": (0.85, 0.15, 0.00),
    "orta": (0.55, 0.35, 0.10),
    "zayif": (0.30, 0.45, 0.25),
}
BILGI_TALIMATI: dict[str, str] = {
    "biliyor": "Bu sorunun konusunu biliyorsun; normal çöz.",
    "kismen": ("Bu sorunun konusunu KISMEN biliyorsun: öğrencilerin bu soruda sık yaptığı tipik bir hatayı yap "
               "(kavramı karıştırmak, işlemin bir adımını atlamak, soruyu yarım okumak gibi; hatanın türünü "
               "kişiliğin belirler) ve o hatanın götürdüğü YANLIŞ şıkkı seç."),
    "bilmiyor": ("Bu sorunun konusunu BİLMİYORSUN: çözmeye çalışma. Doğru şıkkı seçme; yanlış şıklardan birini "
                 "kişiliğine göre (sezgiyle, eleyerek ya da tanıdık görünene bakarak) işaretle."),
    "sansli": ("Bu sorunun konusunu bilmiyorsun ama tahminin tutuyor: doğru şıkkı seç; gerekçen bir tahmin "
               "gerekçesi olsun."),
}


def bilgi_durumu(sira: int, seviye: Seviye, soru: Soru) -> BilgiDurumu:
    """Öğrencinin bu soruyu ne kadar bildiği. Sıra + soru id'siyle sabit tohumlu: aynı sınav aynı sonucu verir,
    düzeltilen soru tekrar testte aynı öğrenciye aynı bilgi durumuyla gider."""
    tohum = int(hashlib.sha256(f"{sira}:{soru.id}".encode()).hexdigest()[:12], 16)
    r = random.Random(tohum)
    biliyor, kismen, _ = BILGI_ORANLARI[seviye]
    z = r.random()
    if z < biliyor:
        return "biliyor"
    if z < biliyor + kismen:
        return "kismen"
    # Bilmeyen öğrenci tahmin eder; şık sayısına göre şansla tutturabilir.
    return "sansli" if r.random() < 1 / len(soru.siklar) else "bilmiyor"

SEVIYE_TARIFI: dict[str, str] = {
    "guclu": "Konuya hakim, çalışkan bir öğrencisin. Çoğu soruyu doğru yaparsın ama insansın: "
             "çok adımlı işlemlerde nadiren dikkatsizlik yapabilirsin.",
    "orta": "Temel kavramları bilirsin ama derin değil. Çok adımlı, yorum gerektiren ya da "
            "ayrıntı isteyen sorularda yanılırsın; emin olmadığında en tanıdık görünen şıkka kayarsın.",
    "zayif": "Konuyu yüzeysel biliyorsun, çok çalışmadın. Birçok soruda emin değilsin; tanıdık kelimeye, "
             "uzun ya da 'mantıklı görünen' şıkka yönelirsin. Kolay sorulardan bazılarını yine de bilirsin. Boş bırakmazsın.",
}
# (anahtar, görünen ad, tarif). Sıra önemli: 2. kişi itirazcı, böylece her sınıfta en az bir itirazcı olur.
KISILIKLER: list[tuple[str, str, str]] = [
    ("titiz", "Titiz", "Her şıkkı tek tek kontrol edersin, işlemi iki kez yaparsın; yavaşsın ama dikkatlisin."),
    ("itirazci", "İtirazcı", "Hocaya karşı çıkmayı seversin: sorunun ifadesini kelime kelime sorgular, "
     "başka bir şıkkın da savunulabileceği ya da sorunun belirsiz olduğu yerleri ararsın. Gerçekten şüpheli "
     "gördüğün soruda 'itiraz' alanına hocaya söyleyeceğin cümleyi yazarsın; ama yine de bir şık seçersin. "
     "Sorun yoksa uydurmazsın."),
    ("aceleci", "Aceleci", "Soruyu hızlı ve yarım okursun; 'değildir', 'en az', 'yalnız' gibi kelimeleri kaçırabilirsin."),
    ("ezberci", "Ezberci", "Tanımları ve formülleri ezbere bilirsin ama hangisinin nerede kullanılacağını karıştırabilirsin."),
    ("sezgici", "Sezgici", "Uzun işleme girmeden sezgiyle, 'doğru gibi duran' şıkkı seçersin."),
    ("kaygili", "Kaygılı", "Sınav kaygın var; bildiğin soruda bile cevabını değiştirmeye meyillisin."),
    ("farkli", "Farklı düşünen", "Soruyu bazen herkesten farklı yorumlarsın; alışılmadık bir okuma yaparsın."),
    ("eleyici", "Eleyici", "Önce yanlış şıkları elersin, kalanlar arasında seçim yaparsın."),
]
# İtiraz eğilimi: kişiliğe göre (itirazcı arar; dikkatliler görürse yazar; diğerleri yalnız bariz sorunda).
ITIRAZ_TARZI = {
    "itirazci": "İtiraz senin tarzın: her soruda ifadeyi sorgula; gerekçeli bir şüphen varsa mutlaka 'itiraz' yaz.",
    "titiz": "Soruyu dikkatle okuduğun için gerçekten bir sorun fark edersen 'itiraz' yaz.",
    "farkli": "Soruyu farklı okuduğunda başka bir yorumun da mümkün olduğunu görürsen 'itiraz' yaz.",
    "eleyici": "Elerken iki şıkkı da eleyemiyorsan ve ikisi de doğru görünüyorsa 'itiraz' yaz.",
}
ITIRAZ_VARSAYILAN = ("Hocaya itiraz etmek senin tarzın değil: yalnız çok bariz bir sorun görürsen "
                     "(ör. hiçbir şık olmuyor) 'itiraz' yaz; ayrıntılı hesap yapıp itiraz aramazsın.")
ZAYIF_ITIRAZ = " Konuya hakim olmadığın için itiraz edecek kadar emin olmazsın; 'itiraz' alanını çok nadiren doldurursun."

ISIMLER = ["Elif", "Mert", "Zeynep", "Kerem", "Defne", "Emir", "Ada", "Yusuf", "Ecrin", "Arda",
           "Nehir", "Kaan", "Duru", "Efe", "Lina", "Baran", "Asya", "Deniz", "Selin", "Ömer"]
AYRINTILAR = [
    "Matematik olimpiyatına hazırlanıyor, sözel sorularda sabırsız.",
    "Futbol takımında, sınavlara antrenman sonrası yorgun giriyor.",
    "Kitap kurdu; uzun soru köklerini sever, işlem hatası yapar.",
    "Dershaneye gidiyor, test tekniği iyi ama konu temeli zayıf.",
    "Resim yapmayı seviyor, şekilli sorularda iyi, formüllerde zorlanıyor.",
    "Kardeşine ders anlatıyor, temel konuları çok sağlam.",
    "Geçen dönem bu dersten zayıf aldı, şimdi telafi etmeye çalışıyor.",
    "Kodlama kulübünde; mantık sorularını sever, ezberden sıkılır.",
    "Satranç oynuyor; her şıkkı adım adım düşünür.",
    "Müzisyen; ritim tutar gibi hızlı çözer, bazen hızdan hata yapar.",
    "Okul gazetesinde yazıyor; ifadedeki belirsizliği hemen fark eder.",
    "Basketbolcu; kolay soruları hızla geçip zorlara vakit ayırır.",
    "Yeni okula geçti, bu sınıfın hocasının soru tarzına alışık değil.",
    "Fen lisesine hazırlanıyor, sayısal sorularda kendine fazla güvenir.",
    "Tiyatro kulübünde; sorunun 'hikâyesine' takılır.",
    "Hafta sonları babasının dükkânında çalışıyor, pratik hesapta hızlı.",
    "Bilim olimpiyatından çıktı, şık tuzaklarına karşı temkinli.",
    "Yabancı dilde iyi; Türkçe soru köklerindeki ince farkları bazen kaçırır.",
    "Sınıf başkanı; sorunun adil olup olmadığına dikkat eder.",
    "Gece geç yatıyor, sabah sınavlarında dalgın olabiliyor.",
]


def seviye_dagilimi(mevcut: int) -> list[Seviye]:
    if not EN_AZ_MEVCUT <= mevcut <= EN_COK_MEVCUT:
        raise ValueError(f"Sınıf mevcudu {EN_AZ_MEVCUT}–{EN_COK_MEVCUT} arası olmalı")
    guclu = max(2, round(mevcut * 0.2))
    zayif = max(2, round(mevcut * 0.3))
    orta = mevcut - guclu - zayif
    return ["guclu"] * guclu + ["orta"] * orta + ["zayif"] * zayif


def ogrenci_profili(sira: int) -> dict:
    """Sıradaki öğrencinin benzersiz kimliği: isim, kişilik, ayrıntı (en çok 20 öğrenci, hepsi farklı)."""
    anahtar, kisilik_ad, _ = KISILIKLER[sira % len(KISILIKLER)]
    return {"isim": ISIMLER[sira % len(ISIMLER)], "kisilik": anahtar, "kisilik_ad": kisilik_ad,
            "ayrinti": AYRINTILAR[sira % len(AYRINTILAR)]}


def ogrenci_listesi(mevcut: int = VARSAYILAN_MEVCUT) -> list[dict]:
    """`basladi` olayındaki sınıf öğrencileri: [{ad, rol, seviye, isim, kisilik, kisilik_ad, ayrinti}]."""
    return [{"ad": f"Ogrenci-{i + 1}", "rol": "sinif", "seviye": s, **ogrenci_profili(i)}
            for i, s in enumerate(seviye_dagilimi(mevcut))]


class OgrenciCevabi(BaseModel):
    soru: int
    cevap: str
    gerekce: str = ""
    itiraz: str = ""


class SinavCevabi(BaseModel):
    cevaplar: list[OgrenciCevabi]


async def ogrenci_coz(ad: str, seviye: Seviye, sira: int, sorular: list[Soru],
                      llm: LLMIstemcisi, yayinci: Yayinci = None) -> OgrenciSonucu:
    p = ogrenci_profili(sira)
    kisilik_tarifi = KISILIKLER[sira % len(KISILIKLER)][2]
    sistem = (f"Sen bir sınıftaki öğrencisin: {p['isim']}. {p['ayrinti']}\n"
              f"Seviyen: {SEVIYE_TARIFI[seviye]}\n"
              f"Kişiliğin ({p['kisilik_ad']}): {kisilik_tarifi}\n"
              "Kişiliğin nasıl düşünüp nasıl yanılacağını belirler. Her sorunun altında [Durumun: …] satırı "
              "o soruyu ne kadar bildiğini söyler; buna KESİNLİKLE uy, kendi bilgin bu satırdan önce gelmez. "
              "Her soru için tek bir şık harfi ve çok kısa (en çok 1 cümle), öğrencinin ağzından gerekçe ver; "
              "gerekçede bu talimattan söz etme. "
              "'itiraz' alanı: soruda iki doğru şık, belirsizlik ya da şıklarda olmayan cevap gibi bir sorun "
              "gördüğünde hocaya söyleyeceğin tek cümle; yoksa boş. Yalnız konusunu bildiğin soruda itiraz yazabilirsin. "
              f"{ITIRAZ_TARZI.get(p['kisilik'], ITIRAZ_VARSAYILAN)}"
              f"{ZAYIF_ITIRAZ if seviye == 'zayif' and p['kisilik'] != 'itirazci' else ''}")
    durumlar = {s.id: bilgi_durumu(sira, seviye, s) for s in sorular}
    metin = "\n\n".join(f"{s.ogrenci_metni()}\n[Durumun: {BILGI_TALIMATI[durumlar[s.id]]}]" for s in sorular)
    try:
        c = await llm.json_cagir(sistem, icerik(metin, sorular), SinavCevabi, sinif="ucuz", sicaklik=0.9)
    except LLMHatasi as e:
        await yayinla(yayinci, {"tip": "hata", "mesaj": f"{ad} cevap veremedi: {str(e)[:160]}", "son": False})
        return OgrenciSonucu(ad=ad, seviye=seviye, cevaplar={s.id: None for s in sorular}, hata=str(e)[:200])

    gelen = {c_.soru: c_ for c_ in c.cevaplar}
    cevaplar: dict[int, str | None] = {}
    gerekceler: dict[int, str] = {}
    itirazlar: dict[int, str] = {}
    for s in sorular:
        oc = gelen.get(s.id)
        cevaplar[s.id] = gecerli_sik(oc.cevap, s.siklar) if oc else None
        if oc and oc.gerekce:
            gerekceler[s.id] = kisalt(oc.gerekce, 160)
        if oc and oc.itiraz.strip():
            itirazlar[s.id] = kisalt(oc.itiraz.strip(), 200)
        olay = {"tip": "ogrenci_cevapladi", "ogrenci": ad, "soru": s.id,
                "cevap": cevaplar[s.id], "gerekce": gerekceler.get(s.id, "")}
        if s.id in itirazlar:
            olay["itiraz"] = itirazlar[s.id]
        await yayinla(yayinci, olay)
    return OgrenciSonucu(ad=ad, seviye=seviye, cevaplar=cevaplar, gerekceler=gerekceler,
                         itirazlar=itirazlar, isim=p["isim"], kisilik=p["kisilik"])


async def sinifi_calistir(sorular: list[Soru], llm: LLMIstemcisi, mevcut: int = VARSAYILAN_MEVCUT,
                          yayinci: Yayinci = None) -> list[OgrenciSonucu]:
    """Tüm sınıf paralel (LLM istemcisinin paralel sınırı içinde). Hata alan öğrenci `hata` ile döner."""
    liste = ogrenci_listesi(mevcut)
    return list(await asyncio.gather(*[
        ogrenci_coz(o["ad"], o["seviye"], i, sorular, llm, yayinci) for i, o in enumerate(liste)
    ]))
