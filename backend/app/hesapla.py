"""Güvenli hesaplama aracı (Zeki ve Başöğretmen için).

eval/exec/sympify KULLANILMAZ: ifade Python `ast` ile yalnız ayrıştırılır, izinli düğümler
tek tek sympy nesnelerine çevrilir. Büyük üs/faktöriyel ve uzun girdiler reddedilir.

Desteklenen: + - * / ** ^ % , sayılar, tek harfli değişkenler, pi, E, izinli fonksiyonlar,
"sol = sag" denklemleri (değişkenlere göre çözülür).
"""
from __future__ import annotations

import ast
import re

import sympy as sp

EN_UZUN_IFADE = 300
EN_BUYUK_US = 1000
EN_BUYUK_FAKTORIYEL = 500
EN_UZUN_SAYI = 40
EN_COK_BASAMAK = 5000  # sonucun tahmini basamak sayısı sınırı

FONKSIYONLAR = {
    "sqrt": sp.sqrt, "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "cot": sp.cot,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "log": sp.log, "ln": sp.log, "exp": sp.exp, "abs": sp.Abs,
    "factorial": sp.factorial, "binomial": sp.binomial,
    "floor": sp.floor, "ceiling": sp.ceiling, "gcd": sp.gcd, "lcm": sp.lcm,
    "simplify": sp.simplify, "expand": sp.expand, "factor": sp.factor,
    "diff": sp.diff, "integrate": sp.integrate, "Rational": sp.Rational,
}
SABITLER = {"pi": sp.pi, "E": sp.E, "e": sp.E}


class HesapHatasi(ValueError):
    pass


def _cevir(dugum: ast.AST) -> sp.Basic:
    if isinstance(dugum, ast.Expression):
        return _cevir(dugum.body)
    if isinstance(dugum, ast.Constant) and type(dugum.value) in (int, float):
        if len(str(dugum.value)) > EN_UZUN_SAYI:
            raise HesapHatasi("Sayı çok uzun")
        return sp.Integer(dugum.value) if isinstance(dugum.value, int) else sp.Float(dugum.value)
    if isinstance(dugum, ast.Name):
        if dugum.id in SABITLER:
            return SABITLER[dugum.id]
        if len(dugum.id) == 1 and dugum.id.isalpha():
            return sp.Symbol(dugum.id)
        raise HesapHatasi(f"Bilinmeyen ad: {dugum.id}")
    if isinstance(dugum, ast.UnaryOp) and isinstance(dugum.op, (ast.USub, ast.UAdd)):
        deger = _cevir(dugum.operand)
        return -deger if isinstance(dugum.op, ast.USub) else deger
    if isinstance(dugum, ast.BinOp):
        sol, sag = _cevir(dugum.left), _cevir(dugum.right)
        op = dugum.op
        if isinstance(op, ast.Add):
            return sol + sag
        if isinstance(op, ast.Sub):
            return sol - sag
        if isinstance(op, ast.Mult):
            return sol * sag
        if isinstance(op, ast.Div):
            if sag == 0:
                raise HesapHatasi("Sıfıra bölme")
            return sol / sag
        if isinstance(op, ast.Mod):
            return sp.Mod(sol, sag)
        if isinstance(op, ast.Pow):
            if sag.is_number and abs(sp.N(sag)) > EN_BUYUK_US:
                raise HesapHatasi("Üs çok büyük")
            if sol.is_number and sag.is_number and sol != 0:
                basamak = abs(sp.N(sag)) * abs(sp.N(sp.log(sp.Abs(sol), 10)))
                if basamak > EN_COK_BASAMAK:
                    raise HesapHatasi("Sonuç çok büyük")
            return sol ** sag
        raise HesapHatasi(f"İzinsiz işlem: {type(op).__name__}")
    if isinstance(dugum, ast.Call):
        if not isinstance(dugum.func, ast.Name) or dugum.func.id not in FONKSIYONLAR or dugum.keywords:
            raise HesapHatasi("İzinsiz fonksiyon çağrısı")
        argumanlar = [_cevir(a) for a in dugum.args]
        if dugum.func.id == "factorial" and argumanlar and argumanlar[0].is_number \
                and abs(sp.N(argumanlar[0])) > EN_BUYUK_FAKTORIYEL:
            raise HesapHatasi("Faktöriyel çok büyük")
        return FONKSIYONLAR[dugum.func.id](*argumanlar)
    raise HesapHatasi(f"İzinsiz ifade: {type(dugum).__name__}")


def _ayristir(metin: str) -> sp.Basic:
    try:
        agac = ast.parse(metin.strip(), mode="eval")
    except SyntaxError as e:
        raise HesapHatasi(f"Sözdizimi hatası: {e.msg}") from e
    return _cevir(agac)


def _bicimle(deger: sp.Basic) -> str:
    deger = sp.simplify(deger)
    if deger.is_number and not deger.is_Integer:
        return f"{deger} ≈ {sp.N(deger, 10)}"
    return str(deger)


def hesapla(ifade: str) -> str:
    """İfadeyi hesaplar ve sonucu metin olarak döner. Hata olursa HesapHatasi."""
    if not isinstance(ifade, str) or not ifade.strip():
        raise HesapHatasi("Boş ifade")
    if len(ifade) > EN_UZUN_IFADE:
        raise HesapHatasi("İfade çok uzun")
    ifade = ifade.replace("^", "**").replace("×", "*").replace("÷", "/").replace("−", "-")
    parcalar = re.split(r"(?<![<>!=])==?(?!=)", ifade)
    if len(parcalar) == 2:
        sol, sag = _ayristir(parcalar[0]), _ayristir(parcalar[1])
        denklem = sp.Eq(sol, sag)
        degiskenler = sorted(denklem.free_symbols, key=str)
        if not degiskenler:
            return "doğru" if sp.simplify(sol - sag) == 0 else "yanlış"
        cozum = sp.solve(denklem, degiskenler, dict=True)
        return str(cozum) if cozum else "çözüm yok"
    if len(parcalar) > 2:
        raise HesapHatasi("Birden fazla '=' var")
    return _bicimle(_ayristir(ifade))


HESAPLA_ARACI = {
    "type": "function",
    "function": {
        "name": "hesapla",
        "description": (
            "Matematik ifadesini kesin hesaplar (sympy). Örnekler: '(11-3)/2', 'sqrt(2)*sqrt(8)', "
            "'2*x+3=11' (denklemi çözer), 'diff(x**3, x)', 'binomial(5,2)'. Python sözdizimi; ^ da olur."
        ),
        "parameters": {
            "type": "object",
            "properties": {"ifade": {"type": "string", "description": "Hesaplanacak ifade"}},
            "required": ["ifade"],
        },
    },
}
