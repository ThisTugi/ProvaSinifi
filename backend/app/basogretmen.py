"""Başöğretmen: ana agent. Karma yapı:

1. Tarama (kod, sabit): her soruya avcılar paralel + sınıf tüm sınavı çözer → istatistik (kod).
2. Teşhis / düzeltme / tekrar test (LLM, tool-calling): Başöğretmen bulguları ve istatistiği okur,
   araçlarla soruyu işaretler ya da sağlam sayar, işaretliyi düzeltir, ilgili avcılarla yeniden test eder.
3. Rapor (kod): önce/sonra ortalama, soru soru bulgular ve düzeltmeler, Başöğretmen'in özeti.

Kodla konan sınırlar: yalnız işaretli soru düzeltilir; soru başına en çok EN_COK_DUZELTME düzeltme;
düzeltmeden sonra tekrar test zorunlu; LLM tur bütçesi; karar verilmeyen soru kod kuralıyla kapanır.
Her araç çağrısı `karar` olayı olarak gerekçesiyle yayınlanır.
"""
from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, ValidationError

from .ajanlar.kayit import AVCILAR, avci_listesi, avcilari_calistir
from .ajanlar.ortak import Yayinci, kisalt, yayinla
from .ajanlar.sinif import VARSAYILAN_MEVCUT, ogrenci_listesi, sinifi_calistir
from .hesapla import HESAPLA_ARACI, HesapHatasi, hesapla
from .istatistik import SinavIstatistigi, sinav_istatistigi, soru_istatistigi
from .llm import LLMHatasi, LLMIstemcisi
from .modeller import AvciSonucu, Bulgu, OgrenciSonucu, Soru, icerik

EN_COK_DUZELTME = 2
EN_COK_LLM_TURU = 16
EN_COK_DURTME = 2
# Tek başına düzeltme sebebi sayılmayan, bilgi amaçlı sinyaller.
BILGI_SEBEPLERI = {"olu_celdirici"}
SEBEPLER = ["yanlis_anahtar", "iki_cevapli", "belirsiz", "ipucu_veriyor", "negatif_ayirt_edicilik", "olu_celdirici"]


# ---------- Rapor modelleri (API.md) ----------

class TurOzeti(BaseModel):
    tur: int
    ortalama: float
    aralik: tuple[int, int]
    gecme_orani: float


class Duzeltme(BaseModel):
    eski: Soru
    yeni: Soru
    aciklama: str
    tekrar_test: str | None = None


class SoruRaporu(BaseModel):
    id: int
    durum: str
    zorluk_p: float
    ayirt_edicilik_d: float | None
    sik_dagilimi: dict[str, int]
    bulgular: list[Bulgu]
    duzeltme: Duzeltme | None = None


class Rapor(BaseModel):
    sinav_id: str
    turlar: list[TurOzeti]
    sorular: list[SoruRaporu]
    ozet: str


# ---------- İç durum ----------

@dataclass
class SoruKaydi:
    orijinal: Soru
    guncel: Soru
    durum: str = "bekliyor"
    sebepler: list[str] = field(default_factory=list)
    bulgular: list[Bulgu] = field(default_factory=list)
    avci_sonuclari: list[AvciSonucu] = field(default_factory=list)
    duzeltme_sayisi: int = 0
    test_bekliyor: bool = False
    aciklamalar: list[str] = field(default_factory=list)
    tekrar_test: str | None = None
    yeni_cevaplar: dict[str, str | None] | None = None  # tekrar testte sınıfın cevapları


def _arac(ad: str, aciklama: str, ozellikler: dict, zorunlu: list[str]) -> dict:
    return {"type": "function", "function": {"name": ad, "description": aciklama, "parameters": {
        "type": "object", "properties": ozellikler, "required": zorunlu}}}


_GEREKCE = {"type": "string", "description": "Hocaya gösterilecek 1-2 cümlelik Türkçe gerekçe"}
_SORU_ID = {"type": "integer"}

ARACLAR = [
    _arac("isaretle", "Soruyu şüpheli olarak işaretler. Yalnız somut kanıt varsa kullan.",
          {"soru_id": _SORU_ID, "sebepler": {"type": "array", "items": {"type": "string", "enum": SEBEPLER}},
           "gerekce": _GEREKCE}, ["soru_id", "sebepler", "gerekce"]),
    _arac("saglam_say", "Soruyu sağlam sayar; dokunulmaz.",
          {"soru_id": _SORU_ID, "gerekce": _GEREKCE}, ["soru_id", "gerekce"]),
    _arac("soruyu_duzelt",
          "İşaretli soruyu düzeltir. Yalnız değişen alanları ver (metin, siklar, anahtar). Konuyu ve zorluğu koru, en az değişikliği yap.",
          {"soru_id": _SORU_ID, "metin": {"type": "string"},
           "siklar": {"type": "object", "additionalProperties": {"type": "string"},
                      "description": "Tüm şıklar, ör. {\"A\": \"...\", \"B\": \"...\"}"},
           "anahtar": {"type": "string"}, "aciklama": _GEREKCE}, ["soru_id", "aciklama"]),
    _arac("tekrar_test_et", "Düzeltilen soruyu seçilen avcılara ve sınıfa yeniden çözdürür.",
          {"soru_id": _SORU_ID,
           "avcilar": {"type": "array", "items": {"type": "string", "enum": list(AVCILAR)},
                       "description": "Sorunla ilgili avcılar (ör. iki cevaplı → Karsit; ipucu → Mal; anahtar → Zeki)"},
           "gerekce": _GEREKCE}, ["soru_id", "avcilar", "gerekce"]),
    HESAPLA_ARACI,
    _arac("bitir", "Tüm sorular karara bağlanınca çağır. Hocaya sade Türkçe özet yaz (biçim sistem talimatının 4. maddesinde).",
          {"ozet": {"type": "string"}}, ["ozet"]),
]

SISTEM = f"""Sen Başöğretmen'sin: bir hocanın çoktan seçmeli sınavını öğrencilerden önce denetleyen deneyimli bir öğretmensin.
Sana her soru için hata avcılarının (Zeki: çözer; Karsit: ikinci doğruyu/belirsizliği arar; Mal: konuyu bilmeden yüzeysel ipucuyla tahmin eder)
bulguları ve simüle sınıfın istatistikleri (p: doğru oranı, D: güçlü−zayıf ayırt edicilik, şık dağılımları) verilecek.

Görevin:
1. HER soru için ya `isaretle` ya `saglam_say` çağır. Somut kanıt yoksa işaretleme: sağlam soruyu bozmak da hatadır.
   Sinyalleri tart: ör. Mal doğru yaptı ama p çok yüksekse soru sadece kolay olabilir; ölü çeldirici tek başına düzeltme sebebi değildir (bilgi).
   `ogrenci_itirazlari`: sınıftaki öğrencilerin hocaya itirazları (isim, seviye, kişilik). Güçlü öğrencinin ya da birden çok
   öğrencinin gerekçeli itirazı ciddi sinyaldir; itirazcı kişilikteki tek bir zayıf öğrencinin itirazı tek başına kanıt değildir.
2. İşaretlediğin soruyu `soruyu_duzelt` ile düzelt: en az değişiklik, konu ve zorluk korunur. Hesap gerekiyorsa `hesapla` kullan.
3. Düzelttikten sonra `tekrar_test_et` ile yalnız ilgili avcılara yeniden çözdür. Sorun sürerse en çok {EN_COK_DUZELTME} kez düzeltebilirsin.
4. Hepsi bitince `bitir` ile hocaya özet yaz. Okuyucu istatistik bilmeyen bir öğretmendir; sade Türkçe, en çok 8 satır:
   - İlk satır: "N sorudan M tanesinde sorun buldum." (sorun yoksa bunu söyle).
   - Her düzeltilen soru için tek satır: "- Soru K: <sorun, gündelik dille>. <ne değişti>." Ör. "- Soru 2: Saat 3'ü
     gösteriyor ama cevap anahtarı D'ydi. Anahtarı A yaptım." Yeniden testin sonucunu sayıyla değil sözle ver
     ("düzeltmeden sonra öğrencilerin hepsi doğru cevabı buldu").
   - Düzeltmediğin ama şüpheli kalan soru varsa: "- Soru K: <neden>, sizin kontrol etmeniz gerekiyor."
   - Son satır: "Kontrol etmeniz gerekenler: ..." (anahtarı değişen ve şüpheli sorular; yoksa yazma).
   YAZMA: p, D, ayırt edicilik, çeldirici, istatistik terimleri; Zeki/Karşıt/Mal/avcı/denetçi gibi iç adlar
   ("bir öğrenci", "güçlü öğrenciler" de); sağlam soruların tek tek gerekçesi; sınıf ortalaması (kod ekler).
Gerekçeler hocaya gösterilir: Türkçe, kısa, kanıta dayalı. Sayı uydurma; sayılar sana verilenlerdir.
Görseller: `gorsel: "ekte"` olan sorunun şekli/grafiği mesajda 'Soru N görseli' olarak ekli; değerleri oradan oku.
`gorsel: "eksik"` olan soru bir şekle/grafiğe dayanıyor ama görsel gelmedi: değer UYDURMA, soruyu düzeltme;
`isaretle` ile `belirsiz` sebebiyle işaretle ve gerekçeye "görsel eksik, hoca şekli kontrol etmeli" yaz."""


class Basogretmen:
    def __init__(self, sinav_id: str, sorular: list[Soru], llm: LLMIstemcisi, yayinci: Yayinci = None,
                 mevcut: int = VARSAYILAN_MEVCUT, avcilar: list[str] | None = None,
                 hedef_ortalama: tuple[float, float] | None = None, gecme_notu: float = 50.0) -> None:
        if not sorular:
            raise ValueError("Sınavda soru yok")
        if len({s.id for s in sorular}) != len(sorular):
            raise ValueError("Soru id'leri tekil olmalı")
        self.sinav_id = sinav_id
        self.llm = llm
        self.yayinci = yayinci
        self.mevcut = mevcut
        self.avcilar = avcilar or list(AVCILAR)
        self.hedef = hedef_ortalama
        self.gecme_notu = gecme_notu
        self.kayit: dict[int, SoruKaydi] = {s.id: SoruKaydi(orijinal=s, guncel=s) for s in sorular}
        self.ogrenciler: list[OgrenciSonucu] = []
        self.ist1: SinavIstatistigi | None = None
        self.ozet: str | None = None

    # ---------- yardımcılar ----------

    async def _olay(self, olay: dict[str, Any]) -> None:
        await yayinla(self.yayinci, olay)

    async def _karar(self, metin: str, arac: str) -> None:
        await self._olay({"tip": "karar", "metin": metin, "arac": arac})

    async def _durum(self, k: SoruKaydi, durum: str) -> None:
        k.durum = durum
        olay: dict[str, Any] = {"tip": "soru_durumu", "soru": k.guncel.id, "durum": durum}
        if durum == "supheli":
            olay["sebepler"] = k.sebepler
        await self._olay(olay)

    # ---------- 1. tarama (kod) ----------

    async def _tarama(self) -> None:
        sorular = [k.orijinal for k in self.kayit.values()]
        await self._olay({"tip": "basladi", "sorular": [s.model_dump() for s in sorular],
                          "ogrenciler": avci_listesi(self.avcilar) + ogrenci_listesi(self.mevcut)})
        for k in self.kayit.values():
            await self._durum(k, "bekliyor")
        await self._karar(f"Tarama başlıyor: {len(sorular)} soru, avcılar {', '.join(self.avcilar)}, "
                          f"{self.mevcut} öğrencilik sınıf.", "avcilari_calistir")
        *avci_sonuclari, ogrenciler = await asyncio.gather(
            *[avcilari_calistir(s, self.llm, self.avcilar, self.yayinci) for s in sorular],
            sinifi_calistir(sorular, self.llm, self.mevcut, self.yayinci),
        )
        self.ogrenciler = ogrenciler
        ist = sinav_istatistigi(sorular, ogrenciler, self.gecme_notu)
        if ist.ogrenci_sayisi == 0:
            # Sınıf yoksa ortalama/p/D anlamsız; sıfırlı sahte bir rapor üretme.
            raise LLMHatasi("Sınıftan hiçbir öğrenci cevap veremedi (LLM servisi ya da ayarları sorunlu).")
        self.ist1 = ist
        for s, sonuclar in zip(sorular, avci_sonuclari):
            k = self.kayit[s.id]
            k.avci_sonuclari = sonuclar
            k.bulgular = [b for a in sonuclar for b in a.bulgular] + ist.sorular[s.id].sinyaller
        await self._olay({"tip": "istatistik", "tur": 1, "ortalama": ist.ortalama, "aralik": list(ist.aralik)})
        await self._karar(f"İstatistik hesaplandı: tahmini ortalama {ist.ortalama} (aralık {ist.aralik[0]}–{ist.aralik[1]}), "
                          f"{ist.ogrenci_sayisi} öğrenci.", "istatistik_hesapla")

    def _durum_ozeti(self) -> str:
        assert self.ist1 is not None
        sorular = []
        for k in self.kayit.values():
            si = self.ist1.sorular[k.orijinal.id]
            sorular.append({
                "id": k.orijinal.id, "metin": k.orijinal.metin, "siklar": k.orijinal.siklar, "anahtar": k.orijinal.anahtar,
                "gorsel": "ekte" if k.orijinal.gorsel else ("eksik" if k.orijinal.gorsel_eksik else None),
                "avcilar": [{"kim": a.kim, "cevap": a.cevap, "gerekce": kisalt(a.gerekce, 200),
                             "bulgular": [f"{b.sebep}: {b.aciklama}" for b in a.bulgular]} for a in k.avci_sonuclari],
                "istatistik": {"p": si.zorluk_p, "D": si.ayirt_edicilik_d, "sik_dagilimi": si.sik_dagilimi,
                               "guclu_dagilimi": si.guclu_dagilimi,
                               "sinyaller": [f"{b.sebep}: {b.aciklama}" for b in si.sinyaller]},
                "ogrenci_itirazlari": self._itirazlar(self.ogrenciler, k.orijinal.id),
            })
        genel = {"ortalama": self.ist1.ortalama, "aralik": self.ist1.aralik, "gecme_orani": self.ist1.gecme_orani,
                 "ogrenci_sayisi": self.ist1.ogrenci_sayisi, "hedef_ortalama": self.hedef}
        return json.dumps({"genel": genel, "sorular": sorular}, ensure_ascii=False)

    @staticmethod
    def _itirazlar(ogrenciler: list[OgrenciSonucu], soru_id: int) -> list[str]:
        """Öğrencilerin bu soruya itirazları (ör. 'Elif (güçlü, İtirazcı): B de olur çünkü ...')."""
        return [f"{o.isim or o.ad} ({o.seviye}, {o.kisilik or '-'}): {o.itirazlar[soru_id]}"
                for o in ogrenciler if soru_id in o.itirazlar]

    # ---------- 2. araçlar ----------

    def _kayit_al(self, args: dict) -> SoruKaydi:
        try:
            return self.kayit[int(args.get("soru_id"))]
        except (TypeError, ValueError, KeyError):
            raise ValueError(f"Geçersiz soru_id: {args.get('soru_id')!r}")

    async def _isaretle(self, a: dict) -> dict:
        k = self._kayit_al(a)
        if k.duzeltme_sayisi:
            return {"hata": "Bu soru zaten düzeltildi; tekrar test sonucuna göre yeniden düzelt ya da sağlam say."}
        sebepler = [s for s in a.get("sebepler") or [] if s in SEBEPLER]
        if not sebepler:
            return {"hata": f"En az bir geçerli sebep gerekli: {SEBEPLER}"}
        k.sebepler = sebepler
        await self._karar(f"{k.guncel.id}. soruyu işaretledim: {a.get('gerekce', '')}", "isaretle")
        await self._durum(k, "supheli")
        return {"tamam": True, "durum": "supheli"}

    async def _saglam_say(self, a: dict) -> dict:
        k = self._kayit_al(a)
        if k.test_bekliyor:
            return {"hata": "Düzeltilen soru önce tekrar_test_et ile denenmeli."}
        await self._karar(f"{k.guncel.id}. soru sağlam: {a.get('gerekce', '')}", "saglam_say")
        await self._durum(k, "saglam")
        return {"tamam": True, "durum": "saglam"}

    async def _duzelt(self, a: dict) -> dict:
        k = self._kayit_al(a)
        if k.durum != "supheli":
            return {"hata": "Yalnız şüpheli (işaretli) soru düzeltilebilir."}
        if k.test_bekliyor:
            return {"hata": "Önceki düzeltme henüz test edilmedi; önce tekrar_test_et."}
        if k.duzeltme_sayisi >= EN_COK_DUZELTME:
            return {"hata": f"Bu soru için {EN_COK_DUZELTME} düzeltme hakkı doldu; sağlam say ya da şüpheli bırak."}
        if k.guncel.gorsel_eksik:
            return {"hata": "Bu soru bir şekle/grafiğe dayanıyor ama görsel gelmedi; değer uydurarak düzeltilemez. "
                            "Şüpheli bırak, gerekçede hocadan şekli kontrol etmesini iste."}
        veri = k.guncel.model_dump()
        for alan in ("metin", "siklar", "anahtar"):
            if a.get(alan):
                veri[alan] = a[alan]
        try:
            yeni = Soru.model_validate(veri)
        except ValidationError as e:
            return {"hata": f"Geçersiz düzeltme: {kisalt(str(e), 300)}"}
        if yeni == k.guncel:
            return {"hata": "Düzeltme hiçbir şeyi değiştirmiyor."}
        eski = k.guncel
        k.guncel, k.duzeltme_sayisi, k.test_bekliyor = yeni, k.duzeltme_sayisi + 1, True
        aciklama = a.get("aciklama", "")
        k.aciklamalar.append(aciklama)
        await self._durum(k, "duzeltiliyor")
        await self._karar(f"{yeni.id}. soruyu düzelttim: {aciklama}", "soruyu_duzelt")
        await self._olay({"tip": "duzeltildi", "soru": yeni.id, "eski": eski.model_dump(),
                          "yeni": yeni.model_dump(), "aciklama": aciklama})
        return {"tamam": True, "yeni_soru": yeni.model_dump(), "kalan_hak": EN_COK_DUZELTME - k.duzeltme_sayisi}

    def _ilgili_avcilar(self, k: SoruKaydi) -> list[str]:
        secilen = [ad for ad in self.avcilar if set(AVCILAR[ad].avladigi) & set(k.sebepler)]
        return secilen or list(self.avcilar)

    async def _tekrar_test(self, a: dict) -> dict:
        k = self._kayit_al(a)
        if not k.test_bekliyor:
            return {"hata": "Test edilecek yeni bir düzeltme yok."}
        avcilar = [x for x in (a.get("avcilar") or []) if x in self.avcilar] or self._ilgili_avcilar(k)
        await self._karar(f"{k.guncel.id}. soruyu yeniden test ediyorum ({', '.join(avcilar)} + sınıf): "
                          f"{a.get('gerekce', '')}", "tekrar_test_et")
        avci_sonuclari, ogrenciler = await asyncio.gather(
            avcilari_calistir(k.guncel, self.llm, avcilar, self.yayinci),
            sinifi_calistir([k.guncel], self.llm, self.mevcut, self.yayinci),
        )
        si = soru_istatistigi(k.guncel, ogrenciler)
        yeni_bulgular = [b for x in avci_sonuclari for b in x.bulgular] + si.sinyaller
        ciddi = [b for b in yeni_bulgular if b.sebep not in BILGI_SEBEPLERI]
        k.test_bekliyor = False
        gecerli = [o for o in ogrenciler if o.hata is None]
        k.yeni_cevaplar = {o.ad: o.cevaplar.get(k.guncel.id) for o in gecerli} if gecerli else None
        if ciddi:
            k.sebepler = sorted({b.sebep for b in ciddi})
            k.tekrar_test = "sorun sürüyor: " + "; ".join(f"{b.kim}: {b.sebep}" for b in ciddi)
            await self._durum(k, "supheli")
        else:
            k.tekrar_test = "temiz"
            await self._durum(k, "saglam")
        return {"durum": k.durum, "p": si.zorluk_p, "D": si.ayirt_edicilik_d, "sik_dagilimi": si.sik_dagilimi,
                "bulgular": [f"{b.kim} {b.sebep}: {b.aciklama}" for b in yeni_bulgular],
                "ogrenci_itirazlari": self._itirazlar(ogrenciler, k.guncel.id),
                "kalan_hak": EN_COK_DUZELTME - k.duzeltme_sayisi}

    async def _hesapla(self, a: dict) -> dict:
        try:
            return {"sonuc": hesapla(str(a.get("ifade", "")))}
        except HesapHatasi as e:
            return {"hata": str(e)}

    async def _arac_calistir(self, ad: str, arguman_metni: str) -> dict:
        try:
            a = json.loads(arguman_metni or "{}")
            if not isinstance(a, dict):
                raise ValueError
        except ValueError:
            return {"hata": "Argümanlar JSON nesnesi olmalı."}
        islem = {"isaretle": self._isaretle, "saglam_say": self._saglam_say, "soruyu_duzelt": self._duzelt,
                 "tekrar_test_et": self._tekrar_test, "hesapla": self._hesapla}.get(ad)
        if ad == "bitir":
            self.ozet = str(a.get("ozet", "")).strip() or None
            return {"tamam": True}
        if islem is None:
            return {"hata": f"Bilinmeyen araç: {ad}"}
        try:
            return await islem(a)
        except ValueError as e:
            return {"hata": str(e)}

    # ---------- 2. döngü (LLM) ----------

    def _kararsizlar(self) -> list[int]:
        return [k.guncel.id for k in self.kayit.values() if k.durum in ("bekliyor", "duzeltiliyor") or k.test_bekliyor]

    async def _dongu(self) -> None:
        mesajlar: list[dict] = [{"role": "system", "content": SISTEM},
                                {"role": "user", "content": icerik(self._durum_ozeti(),
                                                                   [k.orijinal for k in self.kayit.values()])}]
        durtme = 0
        for _ in range(EN_COK_LLM_TURU):
            m = await self.llm.sohbet(mesajlar, sinif="guclu", araclar=ARACLAR, sicaklik=0.2)
            cagrilar = m.get("tool_calls") or []
            if not cagrilar:
                if m.get("content") and not self._kararsizlar():
                    self.ozet = self.ozet or m["content"].strip()
                    return
                if durtme >= EN_COK_DURTME:
                    return
                durtme += 1
                mesajlar += [{"role": "assistant", "content": m.get("content") or ""},
                             {"role": "user", "content": f"Karara bağlanmamış sorular: {self._kararsizlar()}. "
                                                         "Araçları kullanarak devam et; bitince `bitir` çağır."}]
                continue
            mesajlar.append({"role": "assistant", "content": m.get("content"), "tool_calls": cagrilar})
            for c in cagrilar:
                f = c.get("function", {})
                sonuc = await self._arac_calistir(f.get("name", ""), f.get("arguments", ""))
                mesajlar.append({"role": "tool", "tool_call_id": c.get("id", ""),
                                 "content": json.dumps(sonuc, ensure_ascii=False)})
            if self.ozet is not None:
                if not self._kararsizlar():
                    return
                self.ozet = None
                mesajlar.append({"role": "user", "content": f"Bitirmeden önce şu sorular karara bağlanmalı: {self._kararsizlar()}."})

    async def _kapat_kararsizlari(self) -> None:
        """LLM bütçesi bitti ya da hata verdi: kalan sorular kod kuralıyla kapanır."""
        for k in self.kayit.values():
            if k.test_bekliyor:
                try:
                    await self._tekrar_test({"soru_id": k.guncel.id, "gerekce": "Düzeltme test edilmeden kalmıştı."})
                except LLMHatasi:
                    k.test_bekliyor, k.tekrar_test = False, "test edilemedi"
                    await self._durum(k, "supheli")
            elif k.durum == "bekliyor":
                ciddi = [b for b in k.bulgular if b.sebep not in BILGI_SEBEPLERI]
                if ciddi:
                    k.sebepler = sorted({b.sebep for b in ciddi})
                    await self._karar(f"{k.guncel.id}. soru karara bağlanmadı; bulgular olduğu için şüpheli bırakıldı, hoca bakmalı.", "kural")
                    await self._durum(k, "supheli")
                else:
                    await self._karar(f"{k.guncel.id}. soruda bulgu yok; sağlam sayıldı.", "kural")
                    await self._durum(k, "saglam")

    # ---------- 3. rapor (kod) ----------

    def _rapor(self) -> Rapor:
        assert self.ist1 is not None
        turlar = [TurOzeti(tur=1, ortalama=self.ist1.ortalama, aralik=self.ist1.aralik, gecme_orani=self.ist1.gecme_orani)]
        ist_son = self.ist1
        # Tekrar testi sınıf cevabı üretmiş düzeltmeler 2. tura girer; üretmemişse soru eski hâliyle sayılır.
        duzeltilen = [k for k in self.kayit.values() if k.duzeltme_sayisi and k.yeni_cevaplar is not None]
        if duzeltilen:
            ogrenciler = []
            for o in self.ogrenciler:
                cevaplar = dict(o.cevaplar)
                for k in duzeltilen:
                    if k.yeni_cevaplar is not None:
                        cevaplar[k.guncel.id] = k.yeni_cevaplar.get(o.ad)
                ogrenciler.append(o.model_copy(update={"cevaplar": cevaplar}))
            son_sorular = [k.guncel if k in duzeltilen else k.orijinal for k in self.kayit.values()]
            ist_son = sinav_istatistigi(son_sorular, ogrenciler, self.gecme_notu)
            turlar.append(TurOzeti(tur=2, ortalama=ist_son.ortalama, aralik=ist_son.aralik, gecme_orani=ist_son.gecme_orani))
        sorular = []
        for k in self.kayit.values():
            si = ist_son.sorular[k.orijinal.id]
            sorular.append(SoruRaporu(
                id=k.guncel.id, durum=k.durum, zorluk_p=si.zorluk_p, ayirt_edicilik_d=si.ayirt_edicilik_d,
                sik_dagilimi=si.sik_dagilimi, bulgular=k.bulgular,
                duzeltme=Duzeltme(eski=k.orijinal, yeni=k.guncel, aciklama=" / ".join(k.aciklamalar),
                                  tekrar_test=k.tekrar_test) if k.duzeltme_sayisi else None,
            ))
        ozet = self._ortalama_satiri(turlar) + "\n" + (self.ozet or self._kod_ozeti())
        return Rapor(sinav_id=self.sinav_id, turlar=turlar, sorular=sorular, ozet=ozet)

    @staticmethod
    def _ortalama_satiri(turlar: list[TurOzeti]) -> str:
        """Ortalama modele yazdırılmaz: 2. tur, özet yazıldıktan sonra hesaplanır; sayı koddan gelir."""
        sayi = lambda x: f"{x:.1f}".replace(".", ",")
        if len(turlar) > 1:
            return (f"Tahmini sınıf ortalaması: düzeltmeden önce {sayi(turlar[0].ortalama)}, "
                    f"düzeltmeden sonra {sayi(turlar[-1].ortalama)}.")
        return f"Tahmini sınıf ortalaması: {sayi(turlar[0].ortalama)}."

    def _kod_ozeti(self) -> str:
        duzeltilen = [str(k.guncel.id) for k in self.kayit.values() if k.duzeltme_sayisi]
        supheli = [str(k.guncel.id) for k in self.kayit.values() if k.durum == "supheli"]
        parcalar: list[str] = []
        if duzeltilen:
            parcalar.append(f"Düzeltilen sorular: {', '.join(duzeltilen)}.")
        if supheli:
            parcalar.append(f"Kontrol etmeniz gereken sorular: {', '.join(supheli)}.")
        return " ".join(parcalar) or "Sorunlu soru bulunmadı."

    # ---------- giriş ----------

    async def calistir(self) -> Rapor:
        await self._tarama()
        try:
            await self._dongu()
        except LLMHatasi as e:
            await self._olay({"tip": "hata", "mesaj": f"Başöğretmen: {kisalt(str(e), 200)}; kalan sorular kuralla kapatılıyor.",
                              "son": False})
        await self._kapat_kararsizlari()
        rapor = self._rapor()
        if len(rapor.turlar) > 1:
            t = rapor.turlar[-1]
            await self._olay({"tip": "istatistik", "tur": 2, "ortalama": t.ortalama, "aralik": list(t.aralik)})
        await self._karar(rapor.ozet, "bitir")
        return rapor
