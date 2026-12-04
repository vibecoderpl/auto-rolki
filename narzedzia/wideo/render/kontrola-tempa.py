"""Kontrola tempa przed renderem (proces v32). Czyta rzeczywistą oś czasu silnika (sceny z rozdz-*/sceny_r*.py + czasy słów
glos/slowa.json) i ZWRACA KOD 1 z listą naruszeń (z czasem), gdy:
  a) mapa stoi < 6 s albo pinezka / trasa < 4 s (kilka miejsc na jednej mapie: każde ma swoje 4 s, liczone do następnej pinezki);
  b) w trakcie klipu z wypowiedzią (cała jego długość) jest ujęcie inne niż sam klip, nałożona karta/odbitka/rysunek (dozwolony
     tylko podpis źródła i napis z tłumaczeniem), albo klip trwa < 3 s;
  c) osoba pojawia się pierwszy raz (w tekście lektora albo na karcie) bez przedstawienia: lektor w tym samym lub poprzednim
     zdaniu nie mówi, kim jest (słowa roli), i nie ma karty „Imię Nazwisko · rola” w pobliżu wypowiedzenia imienia;
  d) tylko rozdział „Hook”: głos nie rusza od pierwszej klatki, milknie na dłużej niż 1 s (wyjątek: ujęcie muzyczne
     `glos: "obraz"`) albo zdjęcie / plansza idzie bez głosu (szczegóły: luki_glosu.py).
  e) karty z nagłówkami artykułów (beżowa karta): dłuższe niż 4 s albo częściej niż 1 na 30 s (limit z briefu całości
     GTA 6, 28.11; szczegóły i ustawienia: karty_naglowkow.py). Tylko ostrzeżenie, nie blokuje renderu.
Osoby: konfiguracja sceny definiuje OSOBY = [dict(nazwa=, tekst=[formy w tekście lektora], karta=słowo na karcie, rola=[słowa roli])]
oraz opcjonalnie IGNORUJ = [nazwy własne, które nie są osobami]. Każdy „Imię Nazwisko” w tekście spoza OSOBY i IGNORUJ to błąd
(dopisz do jednej z list), żeby nikt nie wszedł bez sprawdzenia.
Użycie: python kontrola-tempa.py <katalog_silnika> <rozdzial>   (film.py woła to sam przed renderem)
"""
import os
import re
import sys
from pathlib import Path

SIL, ROZ = Path(sys.argv[1]), sys.argv[2]
sys.path.insert(0, str(SIL))
sys.path.append(str(Path(__file__).resolve().parent))       # -I nie dodaje folderu skryptu
sys.argv = ["film.py", ROZ]
import film as F  # noqa: E402
from luki_glosu import sprawdz  # noqa: E402
import karty_naglowkow as KN  # noqa: E402

HOOK = ROZ.casefold() == "hook"

CFG = F.CFG
OSOBY = getattr(CFG, "OSOBY", [])
IGNORUJ = set(getattr(CFG, "IGNORUJ", []))
bl = []


def err(t, msg):
    bl.append((t, msg))


def norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


OS = F.OS
SC = {s["nr"]: s for s in F.SCENY}

# ---- a) mapy ----
for u, a, b, *_ in OS:
    if u["typ"] != "mapa":
        continue
    m, D = u["mapa"], b - a
    sek = bool(m.get("sek"))
    if D < 6.0:
        err(a, f"{u['nr']}: mapa stoi tylko {D:.1f} s (min. 6 s)")
    piny = sorted((p[0] if sek else p[0] * D, p[3]) for p in m.get("piny", []))
    for k, (tp, nazwa) in enumerate(piny):
        kon = piny[k + 1][0] if k + 1 < len(piny) else D
        if kon - tp < 4.0:
            err(a + tp, f"{u['nr']}: pinezka „{nazwa}” widoczna {kon - tp:.1f} s (min. 4 s)")
    for tr in m.get("trasy", []):
        ta = tr[0] if sek else tr[0] * D
        if D - ta < 4.0:
            err(a + ta, f"{u['nr']}: trasa na mapie widoczna {D - ta:.1f} s (min. 4 s)")

# ---- b) klipy z wypowiedzią ----
for s in F.SCENY:
    if not F.jest_klip(s):
        continue
    wpisy = [o for o in OS if o[0]["nr"] == s["nr"]]
    dl = next((len(o[4]) / F.SR for o in wpisy if o[4] is not None), 0.0)
    t0 = wpisy[0][1]
    min_dl = 2.0 if HOOK else 3.0          # v66: urywki w montażu hooka od 2 s
    if dl < min_dl:
        err(t0, f"{s['nr']}: klip trwa {dl:.1f} s (min. {min_dl:g} s): wydłuż z transkryptu albo połącz z sąsiednim")
    for o in wpisy:
        u = o[0]
        if u["typ"] != "cytat" or s["typ"] != "cytat":
            err(o[1], f"{s['nr']}: w klipie ujęcie typu „{u['typ']}” (ilustracja/zdjęcie/plansza) zamiast klipu na pełnym ekranie")
        if u.get("el"):
            err(o[1], f"{s['nr']}: na klipie nałożone elementy ({', '.join(e['typ'] for e in u['el'])}); dozwolony tylko podpis źródła")
        if u.get("postac"):
            err(o[1], f"{s['nr']}: na klipie rysunkowa postać")

# ---- c) osoby ----
CZASY_SLOW = []      # (czas, słowo, scena)
for u, a, b, ta, x in OS:
    if x is None or F.jest_klip(SC[u["nr"]]):
        continue
    for w, st, _ in F.SLOWA.get(u["nr"], []):
        CZASY_SLOW.append((ta + st, w, u["nr"]))
CZASY_SLOW.sort()
KARTY = []           # (czas, tekst)
for u, a, b, *_ in OS:
    for e in u.get("el", []):
        if e["typ"] == "karta":
            KARTY.append((a + e["_na"], e["tekst"]))
    for ln in (u.get("plansza") or []):
        KARTY.append((a, ln[0]))
KARTY.sort()


import json  # noqa: E402
_sc = json.loads((F.SIL.parents[1] / "04-scenariusz" / "sceny.json").read_text(encoding="utf-8"))["sceny"]
TEKSTY = {s["nr"]: s.get("tekst", "") for s in _sc}
kolejnosc = [s["nr"] for s in F.SCENY]

widziane = set()
for os_ in OSOBY:
    formy = {norm(f) for f in os_["tekst"]}
    karta_k = norm(os_["karta"])
    zdarz = [(t, "głos", nr) for t, w, nr in CZASY_SLOW if norm(w) in formy]
    zdarz += [(t, "karta", None) for t, tx in KARTY if karta_k in norm(tx)]
    if not zdarz:
        continue
    t0, rodzaj, nr = min(zdarz)
    karty_intro = [t for t, tx in KARTY if karta_k in norm(tx) and "·" in tx and t0 - 1.5 <= t <= t0 + 2.0 + (0 if rodzaj == "głos" else 0.1)]
    ok = bool(karty_intro)
    if not ok and rodzaj == "głos":
        i = kolejnosc.index(nr)
        zdania = " ".join(TEKSTY.get(n, "") for n in kolejnosc[max(i - 1, 0):i + 1]).lower()
        # rola w tym samym lub poprzednim zdaniu (zdanie = scena lub jej połowa po kropce)
        ok = any(r.lower() in zdania for r in os_["rola"])
    if not ok:
        err(t0, f"osoba „{os_['nazwa']}” pojawia się bez przedstawienia (pierwsze wystąpienie: {rodzaj}"
                f"{' w ' + nr if nr else ''}); dodaj kartę „{os_['nazwa']} · rola” w chwili, gdy pada imię")

# nazwy „Imię Nazwisko” w tekście lektora, których nie opisano w OSOBY / IGNORUJ
znane = " ".join(f for o in OSOBY for f in o["tekst"]).lower() + " " + " ".join(IGNORUJ).lower()
for nr in kolejnosc:
    tx = TEKSTY.get(nr, "")
    for m in re.finditer(r"(?<![.!?]\s)(?<!^)\b([A-ZŁŚŻŹĆ][\wąćęłńóśźż'’-]+)\s+([A-ZŁŚŻŹĆ][\wąćęłńóśźż'’-]+)", tx):
        para = f"{m.group(1)} {m.group(2)}"
        if all(w.lower().strip("'’") in znane or any(w.lower().startswith(k[:5]) for k in znane.split()) for w in para.split()):
            continue
        err(0, f"{nr}: „{para}” w tekście lektora nie jest w OSOBY ani IGNORUJ konfiguracji scen")

# ---- e) karty nagłówków artykułów: limit czasu i częstości ----
_lim = getattr(CFG, "KARTY_LIMIT_S", KN.LIMIT_S)
if _lim is not None and not os.environ.get("KARTY_BEZ_LIMITU"):
    _cache = {}
    _uj = [(a, b, str(u.get("przod", "")).replace("_przod.png", ""), KN.czy_karta(u, getattr(F, "WAR", None) or "", CFG, _cache))
           for u, a, b, *_ in OS]
    # Tylko ostrzeżenie (właściciel 28.11): plansza z tekstem na prostym tle bywa dobra, więc nie blokuje renderu.
    UWAGI_KART = KN.naruszenia(_uj, _lim, getattr(CFG, "KARTY_ODSTEP_S", KN.ODSTEP_S))
    for t, m in UWAGI_KART:
        print(f"  UWAGA {t:7.1f} s  {m} (nie blokuje; szef ocenia)")

# ---- d) hook: głos bez luk ----
def ma_ruch(u, dlugosc):
    """Ujęcie "wideo": klip nie kończy się przed ujęciem i jego klatki się zmieniają."""
    from PIL import Image, ImageChops, ImageStat
    kl = F._lista_klatek_cytatu(u["plik"])
    ile = min(len(kl), round(dlugosc * F.FPS))
    if not ile or dlugosc * F.FPS > len(kl) + 3:
        return False
    male = [Image.open(kl[k]).convert("L").resize((64, 36)) for k in sorted({0, ile // 4, ile // 2, 3 * ile // 4, ile - 1})]
    return max(ImageStat.Stat(ImageChops.difference(male[0], m)).mean[0] for m in male) > 1.0


if HOOK:
    obraz = frozenset(s["nr"] for s in _sc if s.get("glos") == "obraz")
    for t, m in sprawdz(OS, F.SR, obraz, ma_ruch):
        err(t, m)

if bl:
    print(f"KONTROLA TEMPA ({ROZ}): {len(bl)} naruszeń")
    for t, m in sorted(bl):
        print(f"  {t:7.1f} s  {m}")
    sys.exit(1)
print(f"KONTROLA TEMPA ({ROZ}): OK (mapy, klipy, osoby{', głos w hooku' if HOOK else ''})")
