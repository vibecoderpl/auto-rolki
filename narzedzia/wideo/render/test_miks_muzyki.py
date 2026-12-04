"""Test domyślnych poziomów muzyki: python -I -X utf8 test_miks_muzyki.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import miks_sciezki as M

for e in ("MUZYKA_HOOK_DB", "MUZYKA_RESZTA_DB", "MUZYKA_PRZEJSCIE_S"):
    os.environ.pop(e, None)
assert M.poziomy_muzyki() == {"hook_db": -5.0, "reszta_db": -2.0, "przejscie_s": 1.0}
# kolejność: film.json < env < jawne
assert M.poziomy_muzyki({"miks": {"hook_db": -8}})["hook_db"] == -8
os.environ["MUZYKA_HOOK_DB"] = "-6"
assert M.poziomy_muzyki({"miks": {"hook_db": -8}})["hook_db"] == -6
assert M.poziomy_muzyki({"miks": {"hook_db": -8}}, hook_db=-4)["hook_db"] == -4
assert M.poziomy_muzyki(hook_db=None)["hook_db"] == -6
del os.environ["MUZYKA_HOOK_DB"]


def db(x):
    return 20 * np.log10(x)


n, k = M.SR * 10, M.SR * 3
g = M.krzywa_muzyki(n, k)
assert g.shape == (n,) and abs(db(g[0]) + 5) < 1e-4 and abs(db(g[k - 1]) + 5) < 1e-4
assert abs(db(g[k + M.SR]) + 2) < 1e-4 and abs(db(g[-1]) + 2) < 1e-4
assert abs(db(g[k + M.SR // 2]) - db((10 ** (-5 / 20) + 10 ** (-2 / 20)) / 2)) < 0.01  # liniowo w 1 s
assert np.all(np.diff(g[k:k + M.SR]) > 0)
g = M.krzywa_muzyki(n, k, hook_db=-9, reszta_db=-1, przejscie_s=0)
assert abs(db(g[0]) + 9) < 1e-4 and abs(db(g[k]) + 1) < 1e-4
assert abs(db(M.krzywa_muzyki(n, None)[0]) + 2) < 1e-4  # bez hooka: cały film -2 dB
assert len(M.krzywa_muzyki(M.SR, M.SR * 5)) == M.SR  # hook dłuższy niż film
try:
    M.poziomy_muzyki(przejscie_s=-1)
    raise SystemExit("brak błędu")
except ValueError:
    pass
print("OK")
