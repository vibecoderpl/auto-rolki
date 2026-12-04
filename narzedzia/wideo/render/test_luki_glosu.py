"""Test luk w głosie hooka: sztuczne tory i sztuczny silnik (całe kontrola-tempa.py), bez plików filmu. python -I -X utf8 test_luki_glosu.py"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).resolve().parent))
from luki_glosu import luki, sprawdz, tor_glosu  # noqa: E402

SR = 48000


def glos(s, amp=0.1):
    return (amp * np.sin(2 * np.pi * 200 * np.arange(round(s * SR)) / SR)).astype(np.float32)


def scena(nr, t, x, **kw):
    return [dict(nr=nr, **kw), t, t + len(x) / SR, t, x]


def wynik(*sceny):
    return [(round(a, 1), round(b, 1)) for a, b in luki(tor_glosu(sceny, SR)[0], SR)]


# przechodzi: głos od początku, przerwy do 1 s
assert wynik(scena("A", 0, glos(3)), scena("B", 3.9, glos(3))) == []
# luka w środku
assert wynik(scena("A", 0, glos(3)), scena("B", 5, glos(3))) == [(3.0, 5.0)]
# ujęcie z samą muzyką (cisza) między głosami = luka
assert wynik(scena("A", 0, glos(3)), scena("B", 3, np.zeros(SR * 2, np.float32), cisza=2), scena("C", 5, glos(2))) == [(3.0, 5.0)]
# brakujący klip na początku: głos nie rusza od pierwszej klatki
assert wynik(scena("A", 0, np.zeros(SR * 2, np.float32)), scena("B", 2, glos(2))) == [(0.0, 2.0)]
# cisza na końcu (zdjęcia z muzyką po ostatnim zdaniu)
assert wynik(scena("A", 0, glos(3)), scena("B", 3, np.zeros(SR * 3, np.float32), cisza=3)) == [(3.0, 6.0)]
# cichy klip (miks go podgłośni) liczy się jako głos
assert wynik(scena("A", 0, glos(3, 0.02))) == []
# trzask nie dzieli luki na dwie krótkie
x = np.zeros(SR * 2, np.float32)
x[SR:SR + 480] = 0.5
assert wynik(scena("A", 0, glos(1)), scena("T", 1, x), scena("B", 3, glos(1))) == [(1.0, 3.0)]
# nic nie mówi
assert wynik(scena("A", 0, np.zeros(SR * 2, np.float32))) == [(0.0, 2.0)]


# ---- wyjątek: oznaczone ujęcie muzyczne ----
def ujecie(nr, od, dl, x=None, typ="wideo", **kw):
    x = np.zeros(round(dl * SR), np.float32) if x is None else x
    return [dict(nr=nr, typ=typ, **kw), od, od + dl, od, x]


def hook(dl, typ="wideo", obraz=("B",), ruch=True):
    """Głos 3 s, scena B bez głosu `dl` s, głos 3 s."""
    sc = [ujecie("A", 0, 3, glos(3)), ujecie("B", 3, dl, typ=typ, cisza=dl), ujecie("C", 3 + dl, 3, glos(3))]
    return [m for _, m in sprawdz(sc, SR, frozenset(obraz), lambda u, d: ruch)]


assert hook(2.7) == [] and hook(3.5) == []
assert any("luka w głosie 3.00–4.50" in m for m in hook(1.5, obraz=()))            # 1,5 s bez oznaczenia
assert any("max 3.5 s" in m for m in hook(5))                                      # oznaczone 5 s
assert any("luka w głosie" in m for m in hook(5))
for zly in ("foto", "plansza"):
    assert any("zdjęcie ani plansza" in m for m in hook(2, typ=zly)), zly
    assert any("zdjęcie ani plansza" in m for m in hook(0.8, typ=zly, obraz=())), zly   # nawet krótkie
assert any("stopklatka" in m for m in hook(2, ruch=False))
dwa = [ujecie("A", 0, 3, glos(3)), ujecie("B", 3, 2, cisza=2), ujecie("C", 5, 2, cisza=2), ujecie("D", 7, 3, glos(3))]
assert any("luka w głosie" in m for _, m in sprawdz(dwa, SR, frozenset("BC")))     # dwa z rzędu
koniec = [ujecie("A", 0, 3, glos(3)), ujecie("B", 3, 2, cisza=2)]
assert any("po nim nie ma głosu" in m for _, m in sprawdz(koniec, SR, frozenset("B")))
# cisza wokół oznaczonego ujęcia dłuższa niż 1 s nadal blokuje
obok = [ujecie("A", 0, 3, np.concatenate([glos(1.5), np.zeros(round(1.5 * SR), np.float32)])), ujecie("B", 3, 2, cisza=2),
        ujecie("C", 5, 3, glos(3))]
assert any("luka w głosie" in m for _, m in sprawdz(obok, SR, frozenset("B")))


ATRAPA = """import numpy as np
from pathlib import Path
SIL = Path(__file__).resolve().parent
SR, SLOWA, CFG = 48000, {}, object()
SCENY = [dict(nr="H01", typ="foto"), dict(nr="H02", typ="foto")]
x = (0.1 * np.sin(np.arange(SR * 3))).astype(np.float32)
OS = [[dict(nr="H01", typ="foto"), 0, 3, 0, x], [dict(nr="H02", typ="foto"), 3, 8, %s, x]]
def jest_klip(s):
    return False
"""


def cala_kontrola(atrapa, sceny='{"sceny": []}'):
    """Kod wyjścia i tekst kontrola-tempa.py na atrapie silnika."""
    with tempfile.TemporaryDirectory() as tmp:
        sil = Path(tmp) / "06-produkcja" / "silnik"
        sil.mkdir(parents=True)
        (Path(tmp) / "04-scenariusz").mkdir()
        (Path(tmp) / "04-scenariusz" / "sceny.json").write_text(sceny, encoding="utf-8")
        (sil / "film.py").write_text(atrapa, encoding="utf-8")
        r = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(Path(__file__).with_name("kontrola-tempa.py")),
                            str(sil), "Hook"], capture_output=True, text=True, encoding="utf-8")
        return r.returncode, r.stdout + r.stderr


kod, tekst = cala_kontrola(ATRAPA % 3.5)
assert kod == 0, tekst
kod, tekst = cala_kontrola(ATRAPA % 5.0)
assert kod == 1 and "luka w głosie 3.00–5.00 s" in tekst, tekst
print("OK: luki w głosie hooka (tory, ujęcia muzyczne, 2 przebiegi kontrola-tempa.py)")


# całe kontrola-tempa.py: oznaczenie z sceny.json i pomiar ruchu na prawdziwych klatkach
ATRAPA_OBRAZ = """import numpy as np
from pathlib import Path
from PIL import Image
SIL = Path(__file__).resolve().parent
SR, FPS, SLOWA, CFG = 48000, 25, {}, object()
SCENY = [dict(nr=n, typ="wideo") for n in ("H01", "H02", "H03")]
x = (0.1 * np.sin(np.arange(SR * 3))).astype(np.float32)
OS = [[dict(nr="H01", typ="foto"), 0, 3, 0, x],
      [dict(nr="H02", typ="wideo", cisza=2, plik="u"), 3, 5, 3, np.zeros(SR * 2, np.float32)],
      [dict(nr="H03", typ="foto"), 5, 8, 5, x]]
def jest_klip(s):
    return False
def _lista_klatek_cytatu(nazwa):
    out = []
    for k in range(50):
        p = SIL / f"{k}.png"
        Image.new("L", (64, 36), %s).save(p)
        out.append(p)
    return out
"""
SCENY_JSON = '{"sceny": [{"nr": "H02", "glos": "obraz"}]}'
kod, tekst = cala_kontrola(ATRAPA_OBRAZ % "(k * 5) % 256", SCENY_JSON)
assert kod == 0, tekst
kod, tekst = cala_kontrola(ATRAPA_OBRAZ % "128", SCENY_JSON)
assert kod == 1 and "stopklatka" in tekst, tekst
kod, tekst = cala_kontrola(ATRAPA_OBRAZ % "(k * 5) % 256")
assert kod == 1 and "luka w głosie 3.00–5.00 s" in tekst, tekst
print("OK: oznaczenie z sceny.json i pomiar ruchu (3 przebiegi)")
