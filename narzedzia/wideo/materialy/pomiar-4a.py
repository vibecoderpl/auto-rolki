"""Krok 4a: pomiar pobranych plikow (rozdzielczosc, ostrosc = wariancja Laplasjanu, jakosc jak w NVIDII),
wpis plik/wymiary/jakosc/ostrosc do materialy.json, zamiany mat<->alt w sceny.json (pole wybor_4a).
Uzycie: python -I pomiar-4a.py  (kopie *.przed-4a tworzone raz)"""
import json, os, shutil, sys
import cv2, numpy as np
sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from film_ustawienia import wczytaj
from katalog_4a import katalog
USTAWIENIA, args = wczytaj(sys.argv[1:])
F = str(USTAWIENIA["folder_filmu"])
OUT = os.path.join(F, "02-research", "pliki")
MJ = os.path.join(F, "02-research", "materialy.json")
SJ = os.path.join(F, "04-scenariusz", "sceny.json")
for p in (MJ, SJ):
    if not os.path.exists(p + ".przed-4a"):
        shutil.copy(p, p + ".przed-4a")
M = json.load(open(MJ, encoding="utf-8"))
S = json.load(open(SJ, encoding="utf-8"))
meta = json.load(open(os.path.join(OUT, "meta-4a.json"), encoding="utf-8"))
P = {p["id"]: p for p in katalog(M)}
RANK = {"dobre": 0, "ok": 1, "slabe": 2, "brak": 3}


def mierz(path):
    data = np.fromfile(path, dtype=np.uint8)
    im = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)
    if im is None:
        return None
    h, w = im.shape
    s = min(1.0, 1600 / max(w, h))
    g = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else im
    return w, h, float(cv2.Laplacian(g, cv2.CV_64F).var())


for i, m in meta.items():
    if not m.get("ok") or i not in P:
        continue
    f = os.path.join(OUT, m["plik"])
    if not os.path.isfile(f) or P[i].get("status_4a") == "odrzucone":
        continue
    r = mierz(f)
    if not r:
        continue
    w, h, lap = r
    zoom = max(1920 / w, 1080 / h)
    jak = "dobre" if zoom <= 1 and lap >= 30 else "ok" if zoom <= 2 and lap >= 12 else "slabe"
    P[i].update({"plik": "02-research/pliki/" + m["plik"], "wymiary": f"{w}x{h}", "jakosc": jak,
                 "powiekszenie": round(zoom, 2), "ostrosc": round(lap, 1)})
    if lap < 30:
        P[i]["ostrosc_uwaga"] = "mało szczegółu / rozmyte"
    if "gettyimages" in m["url"] or "alamy" in m["url"]:
        P[i]["uwaga"] = "źródło agencji (Getty/Alamy): możliwy znak wodny, sprawdzić wzrokowo"
    else:
        P[i].pop("ostrosc_uwaga", None)
    if m.get("nota"):
        P[i]["uwaga_plik"] = m["nota"]


def rank(i):
    if not i or i not in P:
        return 3
    return RANK.get(P[i].get("jakosc", "brak"), 3)


zam = 0
ZAMIENIAJ = "--zamieniaj" in args  # domyślnie NIE zamienia mat<->alt (22.11: cofało wybory użytkownika)
for x in S["sceny"]:
    a, b = x["mat"], x["alt"]
    if not a or not (b and b in P):
        continue
    ra, rb = rank(a), rank(b)
    if ZAMIENIAJ and rb < ra:
        why = f"mat {P[a].get('jakosc', 'brak') if a in P else 'brak'}" + (f" ({P[a].get('wymiary')})" if a in P and P[a].get("wymiary") else " (nie pobrano)") + f", alt {P[b]['jakosc']} ({P[b].get('wymiary')})"
        x["wybor_4a"] = "zamiana mat<->alt: " + why
        x["mat"], x["alt"] = b, a
        zam += 1
json.dump(M, open(MJ, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
json.dump(S, open(SJ, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
import collections
ids = [i for x in S["sceny"] for i in (x["mat"], x["alt"]) if i in P]
print("zamian", zam)
print("jakosc (unikat id mat+alt):", collections.Counter(P[i].get("jakosc", "brak") for i in set(ids)))
print("jakosc samych mat:", collections.Counter(P[x["mat"]].get("jakosc", "brak") if x["mat"] in P else "ilustracja/wideo" for x in S["sceny"]))
