import pytest

from app.hesapla import HesapHatasi, hesapla


@pytest.mark.parametrize("ifade,beklenen", [
    ("(11-3)/2", "4"), ("2^10", "1024"), ("sqrt(2)*sqrt(8)", "4"), ("2*x+3=11", "[{x: 4}]"),
    ("binomial(5,2)", "10"), ("diff(x**3, x)", "3*x**2"), ("(-8)**3", "-512"), ("2+2==4", "doğru"),
])
def test_dogru_sonuc(ifade, beklenen):
    assert hesapla(ifade) == beklenen


@pytest.mark.parametrize("ifade", [
    "__import__('os').system('dir')", "().__class__.__bases__", "open('x')", "a.b", "lambda: 1",
    "9**9**9", "(10**999)**999", "factorial(100000)", "x" * 400, "", "[1,2]", "f(1)", "abc + 1",
    "1/0", "1=2=3",
])
def test_reddedilir(ifade):
    with pytest.raises(HesapHatasi):
        hesapla(ifade)
