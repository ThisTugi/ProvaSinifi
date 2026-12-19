#!/usr/bin/env python3
"""Demo sınavını canlı API üzerinden birkaç kez çalıştırır ve bilerek konmuş
hataların hâlâ yakalandığını kontrol eder.

Kullanım (sunucuda):
    python3 ornek/demo_kontrol.py --adres http://127.0.0.1:8080
Kullanım (dışarıdan):
    python3 ornek/demo_kontrol.py --adres https://group11.gdgoncampusyu.com

Ek kütüphane gerekmez. Her çalıştırma gerçek LLM çağrısı yapar (kota harcar);
sayıları burada kod sayar, LLM değil. Çıkış kodu: 0 geçti, 1 kaldı, 2 çalışmadı.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BEKLENEN = Path(__file__).with_name("beklenen.json")


def istek(adres: str, yol: str, govde: dict | None = None, zaman_asimi: int = 30):
    """(durum_kodu, json) döndürür."""
    veri = None if govde is None else json.dumps(govde).encode("utf-8")
    r = urllib.request.Request(
        adres.rstrip("/") + yol,
        data=veri,
        method="GET" if govde is None else "POST",
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(r, timeout=zaman_asimi) as y:
            return y.status, json.loads(y.read().decode("utf-8"))
    except urllib.error.HTTPError as h:
        metin = h.read().decode("utf-8", "replace")
        try:
            return h.code, json.loads(metin)
        except ValueError:
            return h.code, {"detail": metin[:200]}


def bir_calisma(adres: str, sinav: dict, mevcut: int, sinir_sn: int) -> dict:
    """Sınavı yükler, çalıştırır, raporu bekler ve döndürür."""
    kod, c = istek(adres, "/api/sinav", sinav)
    if kod != 200:
        raise RuntimeError(f"sınav yüklenemedi ({kod}): {c.get('detail')}")
    kod, c = istek(adres, f"/api/sinav/{c['sinav_id']}/calistir", {"sinif_mevcudu": mevcut})
    if kod != 200:
        raise RuntimeError(f"çalıştırılamadı ({kod}): {c.get('detail')}")
    calisma = c["calisma_id"]
    bitis = time.monotonic() + sinir_sn
    while time.monotonic() < bitis:
        time.sleep(5)
        kod, rapor = istek(adres, f"/api/calisma/{calisma}/rapor")
        if kod == 202:
            continue
        if kod != 200:
            raise RuntimeError(f"rapor alınamadı ({kod}): {rapor.get('detail')}")
        if rapor.get("durum") == "hata":
            raise RuntimeError(f"çalışma hata ile bitti: {rapor.get('mesaj')}")
        return rapor
    raise RuntimeError(f"{sinir_sn} sn içinde bitmedi")


def soru_sonucu(soru: dict) -> tuple[bool, set[str]]:
    """(işaretlendi mi, bulgu sebepleri). İşaretlendi = düzeltildi ya da şüpheli kaldı."""
    isaretlendi = soru.get("duzeltme") is not None or soru.get("durum") == "supheli"
    sebepler = {b.get("sebep") for b in soru.get("bulgular") or []}
    return isaretlendi, sebepler


def main() -> int:
    p = argparse.ArgumentParser(description="Demo sınavı tekrar kontrolü")
    p.add_argument("--adres", default="http://127.0.0.1:8080", help="sitenin adresi")
    p.add_argument("--tekrar", type=int, default=3, help="kaç kez çalıştırılsın")
    p.add_argument("--mevcut", type=int, default=10, help="sınıf mevcudu (4-20)")
    p.add_argument("--sinir", type=int, default=900, help="bir çalışma için en çok saniye")
    a = p.parse_args()

    beklenen = json.loads(BEKLENEN.read_text(encoding="utf-8"))["sorular"]

    try:
        kod, saglik = istek(a.adres, "/api/health")
    except OSError as h:
        print(f"Siteye ulaşılamadı ({a.adres}): {h}")
        return 2
    if kod != 200 or not saglik.get("llm_ayarli"):
        print(f"Site hazır değil: {kod} {saglik}")
        return 2
    kod, sinav = istek(a.adres, "/api/ornek-sinav")
    if kod != 200:
        print(f"Demo sınavı alınamadı: {kod} {sinav}")
        return 2
    idler = {str(s["id"]) for s in sinav["sorular"]}
    if idler != set(beklenen):
        print(f"Demo sınavı değişmiş: sınavda {sorted(idler)}, beklenen.json'da {sorted(beklenen)}."
              " ornek/beklenen.json güncellenmeli.")
        return 2

    print(f"Adres: {a.adres} · model: {saglik.get('model_guclu')} / {saglik.get('model_ucuz')}"
          f" · {a.tekrar} tekrar · mevcut {a.mevcut}")

    isaret = {k: 0 for k in beklenen}      # kaç çalışmada işaretlendi
    dogru_tur = {k: 0 for k in beklenen}   # kaç çalışmada beklenen sebep bulgularda
    yakalandi = {k: 0 for k in beklenen}   # işaretlendi ya da beklenen sebep bulgularda
    tamamlanan = 0
    for n in range(1, a.tekrar + 1):
        t0 = time.monotonic()
        try:
            rapor = bir_calisma(a.adres, sinav, a.mevcut, a.sinir)
        except (RuntimeError, OSError, KeyError) as h:
            print(f"  #{n} ÇALIŞMADI: {h}")
            continue
        tamamlanan += 1
        satir = []
        for s in rapor["sorular"]:
            k = str(s["id"])
            isaretlendi, sebepler = soru_sonucu(s)
            tur_var = beklenen[k]["tur"] in sebepler
            isaret[k] += isaretlendi
            dogru_tur[k] += tur_var
            yakalandi[k] += isaretlendi or tur_var
            satir.append(f"S{k}:{'işaretli' if isaretlendi else 'bulgu' if tur_var else 'sağlam'}")
        ort = [t.get("ortalama") for t in rapor.get("turlar", [])]
        print(f"  #{n} {time.monotonic() - t0:.0f} sn · ortalama {ort} · " + "  ".join(satir))

    if tamamlanan == 0:
        print("\nSONUÇ: HİÇBİR ÇALIŞMA TAMAMLANMADI")
        return 2

    esik = math.ceil(tamamlanan * 2 / 3)        # hatalı soru en az bu kadar yakalanmalı
    alarm_siniri = tamamlanan // 3              # temiz soru en çok bu kadar işaretlenebilir
    gecti = True
    print()
    for k in sorted(beklenen, key=int):
        tur = beklenen[k]["tur"]
        if tur == "temiz":
            ok = isaret[k] <= alarm_siniri
            print(f"[{'GEÇTİ' if ok else 'KALDI'}] Soru {k} (temiz): yanlış alarm"
                  f" {isaret[k]}/{tamamlanan} (en çok {alarm_siniri})")
        else:
            ok = yakalandi[k] >= esik
            print(f"[{'GEÇTİ' if ok else 'KALDI'}] Soru {k} ({tur}): yakalandı"
                  f" {yakalandi[k]}/{tamamlanan} (en az {esik}); işaretlendi"
                  f" {isaret[k]}/{tamamlanan}, beklenen sebep bulgularda"
                  f" {dogru_tur[k]}/{tamamlanan}")
        gecti = gecti and ok

    print(f"\nSONUÇ: {'DEMO SINAVI GEÇTİ' if gecti else 'DEMO SINAVI KALDI'}"
          f" ({tamamlanan}/{a.tekrar} çalışma tamamlandı)")
    return 0 if gecti else 1


if __name__ == "__main__":
    sys.exit(main())
