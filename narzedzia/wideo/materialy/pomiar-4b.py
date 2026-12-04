"""Krok 4b: pomiar nowych plikow (meta-4a + meta-4b), wpis do materialy.json, zamiany mat<->alt (wybor_4b)
i wybor kandydatow Gemini (braki-4b/okres-1/mapa.json) dla scen nadal bez dobrego obrazu: pierwszy kandydat w kolejnosci Gemini
o jakosci dobre/ok i ostrosci >= 30. Uzycie: python -I pomiar-4b.py [--zapisz] [--wyjatki 003,004]  (bez --zapisz tylko tabela)"""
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
ZAPIS = "--zapisz" in args
WYJ = set(args[args.index("--wyjatki") + 1].split(",")) if "--wyjatki" in args else set()
M = json.load(open(MJ, encoding="utf-8"))
S = json.load(open(SJ, encoding="utf-8"))
meta = {}
for n in ("meta-4a.json", "meta-4b.json"):
    path = Path(OUT) / n
    if not path.is_file():
        continue
    for k, v in json.loads(path.read_text(encoding="utf-8")).items():
        if v.get("ok") or k not in meta:
            meta[k] = v
P = {p["id"]: p for p in katalog(M)}
RANK = {"dobre": 0, "ok": 1, "slabe": 2, "brak": 3}
def mierz(path):
    im = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    if im is None: return None
    h, w = im.shape
    s = min(1.0, 1600 / max(w, h))
    g = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else im
    return w, h, float(cv2.Laplacian(g, cv2.CV_64F).var())
nowe = 0
for i, m in meta.items():
    if not m.get("ok") or i not in P or P[i].get("plik"): continue
    f = os.path.join(OUT, m["plik"])
    if not os.path.isfile(f) or P[i].get("status_4a") == "odrzucone":
        continue
    r = mierz(f)
    if not r: continue
    w, h, lap = r
    zoom = max(1920 / w, 1080 / h)
    P[i].update({"plik": "02-research/pliki/" + m["plik"], "wymiary": f"{w}x{h}", "jakosc": "dobre" if zoom <= 1 and lap >= 30 else "ok" if zoom <= 2 and lap >= 12 else "slabe",
                 "powiekszenie": round(zoom, 2), "ostrosc": round(lap, 1)})
    if lap < 30: P[i]["ostrosc_uwaga"] = "mało szczegółu / rozmyte (skany i loga bywają ok)"
    if m.get("nota"): P[i]["uwaga_plik"] = m["nota"]
    if "gettyimages" in m["url"] or "alamy" in m["url"]: P[i]["uwaga"] = "źródło agencji: możliwy znak wodny"
    nowe += 1
def rank(i):
    return RANK.get(P[i].get("jakosc", "brak"), 3) if i in P else 3
zam = []
for x in S["sceny"]:
    a, b = x["mat"], x["alt"]
    if a in P and b in P and rank(b) < rank(a):
        x["wybor_4b"] = f"zamiana mat<->alt po 4b: mat {P[a].get('jakosc', 'brak')}, alt {P[b]['jakosc']} ({P[b].get('wymiary')})"
        x["mat"], x["alt"] = b, a
        zam.append(x["nr"])
mapa_path = Path(F) / "02-research/braki-4b/okres-1/mapa.json"
mapa = json.loads(mapa_path.read_text(encoding="utf-8")) if mapa_path.is_file() else {}
wyb = []
for x in S["sceny"]:
    nr = x["nr"]
    if nr not in mapa or nr in WYJ or x["mat"] not in P or rank(x["mat"]) <= 1: continue
    for i in mapa[nr]:
        if i in P and rank(i) <= 1 and P[i].get("ostrosc", 0) >= 30:
            wyb.append((nr, i))
            if ZAPIS:
                old = x["mat"]
                x["alt"] = old
                x["mat"] = i
                x["wybor_4b"] = f"Gemini 4b: {i} ({P[i]['wymiary']}, {P[i]['jakosc']}); {P[i].get('autor','')}; {P[i]['opis'][:110]}"
            break
print("nowo zmierzone", nowe, "zamian", len(zam), zam)
t = {x["nr"]: x for x in S["sceny"]}
for nr, i in wyb:
    print(nr, "|", t[nr]["tekst"][:70], "|", i, P[i]["wymiary"], P[i]["jakosc"], "|", P[i]["opis"][:110])
print("scen z wyborem Gemini:", len(wyb))
if ZAPIS:
    for p in (MJ, SJ):
        if not os.path.exists(p + ".przed-4b-pomiar"): shutil.copy(p, p + ".przed-4b-pomiar")
    json.dump(M, open(MJ, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    json.dump(S, open(SJ, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
