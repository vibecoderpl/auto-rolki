"""Krok 4a (dodatek): dla scen z braki-kandydaci.jsonl wybiera najlepszego pobranego kandydata (jakosc, ostrosc, rozmiar)
i ustawia go jako mat (dotychczasowy mat -> alt, jesli to prawdziwy id) z polem wybor_4a. Uzycie: python -I braki-wybor-4a.py (po pomiar-4a.py)"""
import json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from film_ustawienia import wczytaj
from katalog_4a import katalog
USTAWIENIA, args = wczytaj(sys.argv[1:])
F = str(USTAWIENIA["folder_filmu"])
M = json.load(open(os.path.join(F, "02-research", "materialy.json"), encoding="utf-8"))
SJ = os.path.join(F, "04-scenariusz", "sceny.json")
S = json.load(open(SJ, encoding="utf-8"))
P = {p["id"]: p for p in katalog(M)}
RANK = {"dobre": 0, "ok": 1, "slabe": 2}
byscene = {}
for i, p in P.items():
    if i.startswith("b-") and p.get("jakosc") in RANK and p.get("status_4a") != "odrzucone":
        byscene.setdefault(i.split("-")[1], []).append(p)
zamk, bez = [], []
for x in S["sceny"]:
    c = byscene.get(x["nr"])
    if not c or x.get("wybor_4a"):
        continue
    c = [p for p in c if RANK[p["jakosc"]] <= 1 and p.get("ostrosc", 0) >= 30]
    if not c:
        bez.append(x["nr"])
        continue
    best = sorted(c, key=lambda p: (RANK[p["jakosc"]], -min(p.get("ostrosc", 0), 300) // 50, -int(p["wymiary"].split("x")[0]) * int(p["wymiary"].split("x")[1])))[0]
    old = x["mat"]
    x["wybor_4a"] = f"brak zamkniety: {best['id']} ({best['wymiary']}, {best['jakosc']}, ostrosc {best['ostrosc']}) z {len(byscene[x['nr']])} kandydatow; {best.get('autor', '')}"
    if old and old in P:
        x["alt"] = old
    x["mat"] = best["id"]
    zamk.append(x["nr"])
if "--podglad" not in args and zamk:
    json.dump(S, open(SJ, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("zamkniete:", len(zamk), zamk)
print("kandydaci bez uzytecznego pliku:", bez)
print("sceny z kandydatami (pobranymi):", len(byscene))
