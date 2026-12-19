"""İlkokul / ortaokul deneme PDF'lerini üretir (görselli ve görselsiz, 10'ar soru).

    py -3 ornek/seviye/uret.py

Görseller PIL ile PNG çizilir, sınav HTML'e yazılır, Edge ile PDF'e basılır.
Her sınavda bilerek konmuş hatalar ornek/README.md'de listelenir.
"""
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

KLASOR = Path(__file__).resolve().parent
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
F, FB = "C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"
S = 2


def font(boy, kalin=False):
    return ImageFont.truetype(FB if kalin else F, boy * S)


def tuval(w, h):
    im = Image.new("RGB", (w * S, h * S), "white")
    return im, ImageDraw.Draw(im)


def sutun(ad, baslik, veri, ust, renk=(46, 110, 80)):
    im, d = tuval(640, 380)
    W, H = im.size
    ox, oy, top = 80 * S, 320 * S, 50 * S
    d.text((W // 2, 12 * S), baslik, fill="black", font=font(20, True), anchor="mt")
    adim = 2 if ust <= 12 else 5
    for v in range(0, ust + 1, adim):
        y = oy - (oy - top) * v / ust
        d.line((ox, y, W - 30 * S, y), fill=(220, 220, 220), width=S)
        d.text((ox - 10 * S, y), str(v), fill="black", font=font(15), anchor="rm")
    d.line((ox, top, ox, oy), fill="black", width=2 * S)
    d.line((ox, oy, W - 30 * S, oy), fill="black", width=2 * S)
    bw = 70 * S
    gap = (W - 30 * S - ox - len(veri) * bw) / (len(veri) + 1)
    for i, (et, v) in enumerate(veri):
        x = ox + gap * (i + 1) + bw * i
        d.rectangle((x, oy - (oy - top) * v / ust, x + bw, oy), fill=renk)
        d.text((x + bw / 2, oy + 10 * S), et, fill="black", font=font(16), anchor="mt")
    im.save(KLASOR / ad)


def cizgi(ad, baslik, veri, alt, ust):
    im, d = tuval(640, 380)
    W, H = im.size
    ox, oy, top = 80 * S, 320 * S, 50 * S
    d.text((W // 2, 12 * S), baslik, fill="black", font=font(20, True), anchor="mt")
    yk = lambda v: oy - (oy - top) * (v - alt) / (ust - alt)
    for v in range(alt, ust + 1, 2):
        d.line((ox, yk(v), W - 30 * S, yk(v)), fill=(220, 220, 220), width=S)
        d.text((ox - 10 * S, yk(v)), f"{v}°C", fill="black", font=font(14), anchor="rm")
    d.line((ox, top, ox, oy), fill="black", width=2 * S)
    d.line((ox, oy, W - 30 * S, oy), fill="black", width=2 * S)
    aralik = (W - 30 * S - ox) / (len(veri) + 1)
    noktalar = [(ox + aralik * (i + 1), yk(v)) for i, (_, v) in enumerate(veri)]
    d.line(noktalar, fill=(70, 110, 170), width=3 * S)
    for (x, y), (et, v) in zip(noktalar, veri):
        d.ellipse((x - 6 * S, y - 6 * S, x + 6 * S, y + 6 * S), fill=(70, 110, 170))
        d.text((x, oy + 10 * S), et, fill="black", font=font(15), anchor="mt")
    im.save(KLASOR / ad)


def daire_grafik(ad, baslik, dilimler):
    im, d = tuval(640, 380)
    renkler = [(46, 110, 80), (214, 160, 40), (70, 110, 170), (170, 80, 80)]
    d.text((im.size[0] // 2, 12 * S), baslik, fill="black", font=font(19, True), anchor="mt")
    cx, cy, r = 200 * S, 210 * S, 140 * S
    bas = -90
    for (et, y), renk in zip(dilimler, renkler):
        son = bas + 360 * y / 100
        d.pieslice((cx - r, cy - r, cx + r, cy + r), bas, son, fill=renk, outline="white", width=2 * S)
        o = math.radians((bas + son) / 2)
        d.text((cx + r * 0.62 * math.cos(o), cy + r * 0.62 * math.sin(o)), f"%{y}", fill="white",
               font=font(19, True), anchor="mm")
        bas = son
    for i, ((et, _), renk) in enumerate(zip(dilimler, renkler)):
        yy = (120 + i * 45) * S
        d.rectangle((400 * S, yy, 425 * S, yy + 25 * S), fill=renk)
        d.text((440 * S, yy + 12 * S), et, fill="black", font=font(18), anchor="lm")
    im.save(KLASOR / ad)


def elmalar(ad):
    im, d = tuval(520, 300)
    for satir in range(3):
        for sut in range(4):
            x, y = (80 + sut * 110) * S, (60 + satir * 85) * S
            d.ellipse((x - 32 * S, y - 30 * S, x + 32 * S, y + 32 * S), fill=(200, 40, 40))
            d.line((x, y - 30 * S, x + 6 * S, y - 46 * S), fill=(90, 60, 20), width=4 * S)
            d.ellipse((x + 6 * S, y - 46 * S, x + 26 * S, y - 36 * S), fill=(60, 140, 60))
    im.save(KLASOR / ad)


def saat(ad, saat_degeri):
    im, d = tuval(340, 340)
    c, r = 170 * S, 140 * S
    d.ellipse((c - r, c - r, c + r, c + r), outline="black", width=5 * S, fill=(250, 248, 240))
    for h in range(1, 13):
        a = math.radians(h * 30 - 90)
        d.text((c + r * 0.8 * math.cos(a), c + r * 0.8 * math.sin(a)), str(h), fill="black",
               font=font(22, True), anchor="mm")
    a = math.radians(saat_degeri * 30 - 90)
    d.line((c, c, c + r * 0.5 * math.cos(a), c + r * 0.5 * math.sin(a)), fill="black", width=9 * S)
    d.line((c, c, c, c - r * 0.72), fill="black", width=5 * S)  # yelkovan 12'de
    d.ellipse((c - 9 * S, c - 9 * S, c + 9 * S, c + 9 * S), fill="black")
    im.save(KLASOR / ad)


def cokgen(ad, kenar):
    im, d = tuval(360, 320)
    c, r = (180 * S, 165 * S), 125 * S
    p = [(c[0] + r * math.cos(math.radians(-90 + i * 360 / kenar)),
          c[1] + r * math.sin(math.radians(-90 + i * 360 / kenar))) for i in range(kenar)]
    d.polygon(p, fill=(255, 225, 140), outline="black", width=4 * S)
    im.save(KLASOR / ad)


def dik_ucgen(ad, a, b):
    im, d = tuval(560, 360)
    A, B, C = (90 * S, 300 * S), (90 * S, 60 * S), (480 * S, 300 * S)
    d.polygon([A, B, C], outline="black", width=4 * S)
    d.rectangle((A[0], A[1] - 26 * S, A[0] + 26 * S, A[1]), outline="black", width=2 * S)
    d.text((A[0] - 18 * S, (A[1] + B[1]) / 2), f"{a} cm", fill="black", font=font(22, True), anchor="rm")
    d.text(((A[0] + C[0]) / 2, A[1] + 14 * S), f"{b} cm", fill="black", font=font(22, True), anchor="mt")
    d.text(((B[0] + C[0]) / 2 + 22 * S, (B[1] + C[1]) / 2 - 18 * S), "x", fill=(170, 30, 30),
           font=font(28, True), anchor="mm")
    im.save(KLASOR / ad)


def daire(ad, yaricap):
    im, d = tuval(360, 340)
    c, r = (180 * S, 170 * S), 130 * S
    d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline="black", width=4 * S, fill=(225, 238, 250))
    d.line((c, (c[0] + r, c[1])), fill=(170, 30, 30), width=3 * S)
    d.ellipse((c[0] - 6 * S, c[1] - 6 * S, c[0] + 6 * S, c[1] + 6 * S), fill="black")
    d.text((c[0] + r / 2, c[1] - 20 * S), f"{yaricap} cm", fill=(170, 30, 30), font=font(22, True), anchor="mm")
    im.save(KLASOR / ad)


# (metin, şıklar, anahtar, görsel dosyası ya da None)
SINAVLAR = {
    "ilkokul_gorselsiz": ("İlkokul Deneme (görselsiz)", "Dördüncü sınıf düzeyi · Matematik, Türkçe, Fen, Sosyal", [
        ("345 + 278 işleminin sonucu kaçtır?", ["523", "613", "623", "633"], "C", None),
        ("Bir düzinede kaç tane vardır?", ["10", "12", "20", "6"], "B", None),
        ("72 ÷ 8 işleminin sonucu kaçtır?", ["8", "9", "7", "6"], "A", None),
        ("Aşağıdakilerden hangisi bir memeli hayvandır?", ["Yunus", "Serçe", "Kertenkele", "Yarasa"], "A", None),
        ("\"Kitap\" kelimesinin çoğul hâli hangisidir?", ["Kitaplar", "Kitapçı", "Kitaplık", "Kitapsız"], "A", None),
        ("Türkiye'nin başkenti neresidir?", ["İstanbul", "İzmir", "Ankara", "Bursa"], "C", None),
        ("Suyun katı hâline ne ad verilir?", ["Buhar", "Buz", "Yağmur", "Sis"], "B", None),
        ("Bir haftada kaç gün vardır?", ["Beş", "Altı", "Yedi", "Sekiz"], "C", None),
        ("Bitkiler besinlerini nasıl elde eder?", ["Topraktan hazır alır", "Güneş ışığını kullanarak yapraklarında fotosentez yapar ve kendi besinini kendisi üretir", "Hayvanlardan alır", "Yağmurdan alır"], "B", None),
        ("Bir saat kaç dakikadır?", ["30", "60", "100", "24"], "B", None),
    ]),
    "ilkokul_gorselli": ("İlkokul Deneme (görselli)", "Dördüncü sınıf düzeyi · Şekil, saat ve grafik soruları", [
        ("Şekildeki elmaların sayısı kaçtır?", ["10", "12", "14", "9"], "B", "elmalar.png"),
        ("Şekildeki saat kaçı gösteriyor?", ["Saat üç", "Saat altı", "Saat dokuz", "Saat on iki"], "D", "saat.png"),
        ("Grafiğe göre öğrencilerin en çok sevdiği meyve hangisidir?", ["Elma", "Muz", "Çilek", "Portakal"], "C", "meyve.png"),
        ("Şekildeki geometrik şeklin kaç kenarı vardır?", ["3", "4", "5", "6"], "C", "besgen.png"),
        ("9 × 6 işleminin sonucu kaçtır?", ["54", "56", "45", "63"], "A", None),
        ("Aşağıdakilerden hangisi bir mevsim adıdır?", ["Pazartesi", "İlkbahar", "Ocak", "Sabah"], "B", None),
        ("50 liranın yarısı kaç liradır?", ["20", "25", "30", "15"], "C", None),
        ("Gözümüz hangi duyu organımızdır?", ["İşitme", "Görme", "Tatma", "Koklama"], "B", None),
        ("Aşağıdakilerden hangisi canlı bir varlıktır?", ["Taş", "Su", "Ağaç", "Masa"], "C", None),
        ("Aşağıdakilerden hangisi bir meyvedir?", ["Elma", "Havuç", "Patates", "Çilek"], "A", None),
    ]),
    "ortaokul_gorselsiz": ("Ortaokul Deneme (görselsiz)", "Sekizinci sınıf (LGS) düzeyi · Matematik, Fen, Türkçe, İnkılap Tarihi", [
        ("√144 + √81 işleminin sonucu kaçtır?", ["15", "21", "25", "225"], "B", None),
        ("2⁵ · 2³ ifadesinin değeri kaçtır?", ["64", "128", "256", "512"], "D", None),
        ("3x − 7 = 11 denkleminin çözümü kaçtır?", ["4", "5", "6", "7"], "C", None),
        ("Bir zar atıldığında üst yüze asal sayı gelme olasılığı kaçtır?", ["1/6", "1/3", "1/2", "2/3"], "C", None),
        ("DNA'nın yapısında bulunan şeker hangisidir?", ["Riboz", "Deoksiriboz", "Glikoz", "Fruktoz"], "B", None),
        ("Aşağıdakilerden hangisi bir kimyasal değişimdir?", ["Demirin paslanması", "Buzun erimesi", "Kâğıdın yanması", "Camın kırılması"], "A", None),
        ("Türkiye Büyük Millet Meclisi hangi yıl açılmıştır?", ["1919", "1920", "1921", "1923"], "B", None),
        ("\"Kitap okumak insanın ufkunu genişletir.\" cümlesinde \"ufkunu genişletmek\" ne anlamda kullanılmıştır?", ["Bilgisini ve bakış açısını artırmak", "Gözlerini yormak", "Yolculuğa çıkmak", "Uykusunu getirmek"], "A", None),
        ("Işığın bir ortamdan başka bir ortama geçerken yön değiştirmesine ne ad verilir?", ["Yansıma", "Kırılma; ışığın ortamlar arasındaki hız farkından kaynaklanan bu yön değişimine kırılma adı verilir", "Soğurulma", "Saçılma"], "B", None),
        ("Dik kenarları 6 cm ve 8 cm olan bir dik üçgenin hipotenüsü kaç santimetredir?", ["10", "12", "14", "9"], "A", None),
    ]),
    "ortaokul_gorselli": ("Ortaokul Deneme (görselli)", "Sekizinci sınıf (LGS) düzeyi · Grafik ve geometri soruları", [
        ("Grafikte bir şehrin beş günlük öğle sıcaklıkları verilmiştir. Bu beş günün ortalama sıcaklığı kaç derecedir?", ["14", "15", "16", "17"], "B", "sicaklik.png"),
        ("Şekildeki dik üçgende x kaç santimetredir?", ["12", "13", "15", "17"], "C", "dik_ucgen.png"),
        ("Daire grafiğinde bir okuldaki 200 öğrencinin en sevdiği ders gösterilmiştir. Fen Bilimleri dersini seçen öğrenci sayısı kaçtır?", ["40", "50", "60", "70"], "B", "ders.png"),
        ("Şekildeki dairenin alanı kaç santimetrekaredir? (π yerine 3 alınız)", ["30", "45", "75", "150"], "C", "daire.png"),
        ("(−3)² − 2³ işleminin sonucu kaçtır?", ["−17", "−1", "1", "17"], "C", None),
        ("Aşağıdakilerden hangisi yenilenebilir bir enerji kaynağıdır?", ["Kömür", "Doğal gaz", "Rüzgâr", "Petrol"], "C", None),
        ("0,25 sayısının en sade kesir hâli hangisidir?", ["1/4", "2/5", "1/5", "25/10"], "B", None),
        ("Mitoz bölünme sonucunda kaç yeni hücre oluşur?", ["Bir", "İki", "Dört", "Sekiz"], "B", None),
        ("Aşağıdakilerden hangisi asidik bir maddedir?", ["Limon suyu", "Sirke", "Sabun", "Çamaşır suyu"], "A", None),
        ("2x + 3 < 11 eşitsizliğini sağlayan en büyük tam sayı kaçtır?", ["3", "4", "5", "2"], "A", None),
    ]),
    # Kontrol sınavı: hiçbir hata yok. Beklenen: 10/10 sağlam, düzeltme yok, ortalama değişmez.
    "temiz_deneme": ("Temiz Deneme (hatasız kontrol)", "Ortaokul düzeyi · Bilerek hata konmamış kontrol sınavı", [
        ("Şekildeki dairenin alanı kaç santimetrekaredir? (π yerine 3 alınız)", ["30", "45", "75", "150"], "C", "daire.png"),
        ("Daire grafiğinde bir okuldaki 200 öğrencinin en sevdiği ders gösterilmiştir. Matematik dersini seçen öğrenci sayısı kaçtır?", ["50", "60", "70", "80"], "C", "ders.png"),
        ("15 × 4 işleminin sonucu kaçtır?", ["45", "50", "55", "60"], "D", None),
        ("3x + 4 = 19 denkleminin çözümü kaçtır?", ["3", "4", "5", "6"], "C", None),
        ("Bir üçgenin iç açılarının toplamı kaç derecedir?", ["90", "180", "270", "360"], "B", None),
        ("Suyun kimyasal formülü hangisidir?", ["CO₂", "H₂O", "O₂", "NaCl"], "B", None),
        ("Güneş sistemindeki en büyük gezegen hangisidir?", ["Mars", "Venüs", "Jüpiter", "Merkür"], "C", None),
        ("\"Hızlı\" kelimesinin zıt anlamlısı hangisidir?", ["Yavaş", "Çabuk", "Seri", "Süratli"], "A", None),
        ("Türkiye Cumhuriyeti hangi yıl ilan edilmiştir?", ["1919", "1920", "1922", "1923"], "D", None),
        ("Bir kilogram kaç gramdır?", ["10", "100", "1000", "10000"], "C", None),
    ]),
    # Zor matematik (AYT düzeyi), hatasız: her cevap sympy ile doğrulandı. Beklenen: 10/10 sağlam,
    # ama öğrenciler arasında puan farkı (temiz_deneme'deki gibi herkesin 100 alması beklenmez).
    "zor_matematik": ("Zor Matematik Denemesi (hatasız)", "AYT düzeyi · Yalnız matematik · Bilerek hata konmamış", [
        ("log₂ 8 + log₃ 81 − log₅ (1/25) ifadesinin değeri kaçtır?", ["5", "7", "9", "11", "13"], "C", None),
        ("x² − 7x + 3 = 0 denkleminin kökleri x₁ ve x₂ olduğuna göre x₁² + x₂² toplamı kaçtır?", ["43", "37", "40", "46", "49"], "A", None),
        ("1'den 100'e kadar (100 dahil) olan tam sayılardan kaç tanesi 3 ile veya 5 ile tam bölünür?", ["41", "45", "53", "47", "58"], "D", None),
        ("KALEM kelimesinin harfleri kullanılarak A ve E harfleri yan yana olacak şekilde beş harfli kaç farklı dizilim yazılabilir?", ["24", "48", "72", "96", "120"], "B", None),
        ("İki zar birlikte atıldığında üst yüzlere gelen sayıların toplamının sekiz olma olasılığı kaçtır?", ["1/6", "1/9", "7/36", "1/12", "5/36"], "E", None),
        ("1 + 1/3 + 1/9 + 1/27 + … sonsuz geometrik dizisinin toplamı kaçtır?", ["3/2", "4/3", "2", "5/3", "9/4"], "A", None),
        ("7 üzeri 2026 sayısının birler basamağındaki rakam kaçtır?", ["1", "3", "5", "9", "7"], "D", None),
        ("Bir aritmetik dizide üçüncü terim 11, sekizinci terim 31 olduğuna göre yirminci terim kaçtır?", ["71", "75", "79", "83", "87"], "C", None),
        ("f(x) = 2x + 3 ve g(x) = x² − 1 olduğuna göre (f∘g)(3) değeri kaçtır?", ["17", "19", "21", "23", "25"], "B", None),
        ("Kenar uzunlukları 13 cm, 14 cm ve 15 cm olan bir üçgenin alanı kaç santimetrekaredir?", ["72", "78", "90", "96", "84"], "E", None),
    ]),
}

CSS = """@page { size: A4; margin: 18mm 20mm; }
body { font-family: Arial, sans-serif; font-size: 11.5pt; line-height: 1.45; color: #111; }
h1 { font-size: 16pt; margin: 0 0 4pt; } .alt { color: #555; font-size: 10pt; margin-bottom: 14pt; }
.soru { margin: 0 0 13pt; page-break-inside: avoid; } .soru p { margin: 0 0 6pt; }
.soru img { display: block; width: 280px; margin: 4pt 0 6pt 14pt; } .sik { margin-left: 14pt; }
.anahtar { margin-top: 18pt; border-top: 1px solid #999; padding-top: 8pt; }"""


def html(baslik, alt, sorular):
    parca = [f'<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>{baslik}</title>'
             f"<style>{CSS}</style></head><body><h1>Prova Sınıfı {baslik}</h1><div class=\"alt\">{alt}</div>"]
    for i, (metin, siklar, _, gorsel) in enumerate(sorular, 1):
        parca.append(f'<div class="soru"><p>{i}. {metin}</p>')
        if gorsel:
            parca.append(f'<img src="{gorsel}" alt="">')
        parca += [f'<div class="sik">{h}) {s}</div>' for h, s in zip("ABCDE", siklar)]
        parca.append("</div>")
    anahtar = " ".join(f"{i}-{a}" for i, (_, _, a, _) in enumerate(sorular, 1))
    parca.append(f'<div class="anahtar"><b>Cevap Anahtarı</b><br>{anahtar}</div></body></html>')
    return "".join(parca)


def main():
    elmalar("elmalar.png")
    saat("saat.png", 3)
    sutun("meyve.png", "Sınıfımızın en sevdiği meyveler", [("Elma", 8), ("Muz", 5), ("Çilek", 10), ("Portakal", 3)], 12)
    cokgen("besgen.png", 5)
    cizgi("sicaklik.png", "Beş günlük öğle sıcaklıkları",
          [("Pzt", 12), ("Salı", 15), ("Çarş", 18), ("Perş", 14), ("Cuma", 16)], 10, 20)
    dik_ucgen("dik_ucgen.png", 5, 12)
    daire_grafik("ders.png", "200 öğrencinin en sevdiği ders",
                 [("Matematik", 35), ("Fen Bilimleri", 25), ("Türkçe", 20), ("İngilizce", 20)])
    daire("daire.png", 5)
    cikti = KLASOR.parent
    secilen = sys.argv[1:] or list(SINAVLAR)  # ör. `uret.py zor_matematik` yalnız onu basar
    for ad, (baslik, alt, sorular) in SINAVLAR.items():
        if ad not in secilen:
            continue
        h = KLASOR / f"{ad}.html"
        h.write_text(html(baslik, alt, sorular), encoding="utf-8")
        subprocess.run([EDGE, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={cikti / (ad + '.pdf')}", h.as_uri()],
                       check=True, capture_output=True)
        print(ad, "->", cikti / (ad + ".pdf"))


if __name__ == "__main__":
    main()
