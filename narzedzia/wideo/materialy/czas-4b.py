"""Krok 4b: zasada 'nigdy wspolczesne zdjecie w miejscu przeszlosci'. Rok z pola data materialu mat vs lata okresu rozdzialu
(z sceny.json plan). Gdy mat pozniejszy o >3 lata, a tekst bez 'dzis/dzisiaj/pozniej' -> alt jesli pasuje czasem, inaczej ilustracja (wybor_4b).
Uzycie: python -I czas-4b.py [--zapisz]"""
import json, os, re, shutil, sys
sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from film_ustawienia import wczytaj
from katalog_4a import katalog
USTAWIENIA, args = wczytaj(sys.argv[1:])
F = str(USTAWIENIA["folder_filmu"])
SJ = os.path.join(F, "04-scenariusz", "sceny.json")
D = json.load(open(SJ, encoding="utf-8"))
P = {p["id"]: p for p in katalog(json.load(open(os.path.join(F, "02-research", "materialy.json"), encoding="utf-8")))}
kon = {}
for r, t, *_ in D["plan"]:
    y = re.findall(r"(\d{4})", t)
    kon[str(r)] = int(y[-1]) if y else None
def rok(i):
    p = P.get(i, {})
    d = p.get("data_kadru_4a") or p.get("data") or ""
    m = re.match(r"(\d{4})", str(d))
    return int(m.group(1)) if m else None
zam = []
for x in D["sceny"]:
    k = x.get("rok_sceny_4a") or kon.get(str(x["rozdzial"])); a = rok(x["mat"])
    b = rok(x["alt"])
    if k and b and b > k and not x.get("kontekst_alt_4a"):
        print(x["nr"], x["rozdzial"], "do", k, "alt", x["alt"], b, "-> wyklucz z alternatyw")
        zam.append(x["nr"] + "/alt")
        if "--zapisz" in args:
            x["alt"] = ""
            b = None
    if not k or not a or a <= k or x.get("kontekst_archiwum_4a"):
        continue
    if b and b <= k and P[x["alt"]].get("plik") and P[x["alt"]].get("status_4a") != "odrzucone":
        nm, na, c = x["alt"], x["mat"], "alt"
    else:
        nm, na, c = "ilustracja", x["mat"], "ilustracja"
    zam.append(x["nr"])
    print(x["nr"], x["rozdzial"], "do", k, "mat", x["mat"], a, "->", c, nm, "|", x["tekst"][:60])
    if "--zapisz" in args:
        x["wybor_4b"] = f"czas: mat {x['mat']} z {a}, rozdzial do {k} (wspolczesne w miejscu przeszlosci) -> {c}"
        x["mat"], x["alt"] = nm, (na if c == "alt" else "")
print(len(zam))
if "--zapisz" in args and zam:
    if not os.path.exists(SJ + ".przed-4a"):
        shutil.copy2(SJ, SJ + ".przed-4a")
    json.dump(D, open(SJ, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
