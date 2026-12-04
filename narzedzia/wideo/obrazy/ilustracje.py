"""Prompty ilustracji (sceny mat=ilustracja z sceny.json, bez plansz słowo po słowie 187/311) + kolejki dla 4 workerów.
python -X utf8 ilustracje.py -> prompty/il<nr>.txt, prompty/il<nr>-plate.txt, kolejki/il-{1..4}.txt (faza 1), kolejki/pl-{1..4}.txt (plate)
Plate: tylko gdy w kadrze są ludzie (do 2.5D); bez ludzi plate = kopia ilustracji (robi to dolepiaj_plate.py / komenda cp w raporcie)."""
import json, re
from pathlib import Path
import sys
for _parent in Path(__file__).resolve().parents:
    _narzedzia = _parent if _parent.name == "narzedzia-wideo" else _parent / "narzedzia-wideo"
    if (_narzedzia / "film_ustawienia.py").is_file():
        sys.path.insert(0, str(_narzedzia))
        break
from film_ustawienia import wczytaj
USTAWIENIA, args = wczytaj(sys.argv[1:])
FILM = USTAWIENIA["folder_filmu"]
D = FILM / "06-produkcja/wspolne"
GRAFIKI = USTAWIENIA.get("grafiki", {})
SC = json.load(open(FILM / "04-scenariusz/sceny.json", encoding="utf-8"))["sceny"]
SKIP = set(GRAFIKI.get("pomin_scen", []))
OPIS = GRAFIKI.get("opisy_scen", {})
KARTY = GRAFIKI.get("sceny_z_kartami", {})
LUDZIE = set(GRAFIKI.get("sceny_z_ludzmi", []))
UWAGI = GRAFIKI.get("uwagi_scen", {})
for folder in ("prompty", "kolejki", "ilustracje"):
    (D / folder).mkdir(parents=True, exist_ok=True)
WSTEP = (f"Nowe zadanie (film o {USTAWIENIA['bohater_miejscownik']}, produkcja ilustracji). NIE uruchamiaj poleceń powłoki i NIE zapisuj plików, tylko wygeneruj obraz. Wygeneruj DOKŁADNIE JEDEN obraz "
         "narzędziem do obrazów: POJEDYNCZY obraz 16:9 na cały kadr, bez planszy, siatki, ramek i marginesów. Na końcu odpowiedz jednym krótkim zdaniem.\n\n")
STYL = ("Style: a fine black ink crosshatched engraving illustration on warm off-white paper (cream #F3EBDD), black lines with white and light grey fills, "
        "no colour except the warm paper tone, exactly the drawing hand of reference image 1. Calm documentary mood, gentle, not a caricature. Leave some calm empty space in the frame. "
        "No text, letters, logos or captions anywhere (blank signs and screens are fine; a single simple word only where the description below explicitly names it).")
ep = {}
q, qp, rows = [], [], []
for x in SC:
    if x["mat"] != "ilustracja" or x["nr"] in SKIP: continue
    nr = x["nr"]
    opis = (x.get("opis") or OPIS.get(nr, "")).strip()
    opis = re.sub(r"^(Ilustracja w stylu 1|Rysunkowa ilustracja|Rysunek w stylu \w+|Ilustracja|Rysunek)[:\s]*", "", opis).strip()
    if nr in OPIS: opis = OPIS[nr]
    refs = [D / "ref/styl-ilustracja.png"]
    t = WSTEP + "Referencja: obraz 1 = WZÓR STYLU rysunku (tusz, kreskowanie, papier). Treść obrazu 1 zignoruj, kopiuj tylko styl.\n"
    for k in KARTY.get(nr, []):
        if k:
            refs.append(D / f"karta/{k}.png")
            t += f"Obraz {len(refs)} = arkusz rysunkowego {USTAWIENIA['bohater_dopelniacz']} ({k}): jego twarz, wiek i ubranie (rysuj go dokładnie tak, ubranie i fryzura jak na arkuszu"
            t += ", dziecięca wersja)" if k == "dziecko" else ")"
            t += ".\n"
    if nr in UWAGI: t += f"Uwaga: {UWAGI[nr]}\n"
    t += f'\nNarrator says: "{x["tekst"]}"\nILUSTRACJA (pokaż dokładnie to, co mówi lektor): {opis}\n{STYL}\n'
    (D / "prompty" / f"il{nr}.txt").write_text(t, encoding="utf-8", newline="\n")
    out = D / "ilustracje" / f"{nr}.png"
    q.append("|".join([str(D / "prompty" / f"il{nr}.txt"), str(out)] + [str(r) for r in refs]))
    if nr in LUDZIE:
        pl = (WSTEP + "Referencja: obraz 1 = ilustracja, którą właśnie zrobiłeś.\nReproduce reference image 1 EXACTLY: same framing, same engraving style, same paper tone, "
              "same room, furniture, props and objects at the same positions. The ONLY change: every person is completely removed (no people, no hands, no silhouettes). "
              "Where they were, show the background, floor and furniture continued naturally. Everything else stays. No text.\n")
        (D / "prompty" / f"il{nr}-plate.txt").write_text(pl, encoding="utf-8", newline="\n")
        qp.append("|".join([str(D / "prompty" / f"il{nr}-plate.txt"), str(D / "ilustracje" / f"{nr}_plate.png"), str(out)]))
    rows.append(nr)
for pref, lst in (("il", q), ("pl", qp)):
    for i in range(4):
        (D / f"kolejki/{pref}-{i+1}.txt").write_text("\n".join(l for j, l in enumerate(lst) if j % 4 == i) + "\n", encoding="utf-8", newline="\n")
(D / "ilustracje/lista.txt").write_text(" ".join(rows), encoding="utf-8")
(D / "ilustracje/bez_ludzi.txt").write_text(" ".join(n for n in rows if n not in LUDZIE), encoding="utf-8")
print(len(q), "ilustracji,", len(qp), "plate (z ludźmi),", len(rows) - len(qp), "bez ludzi (plate = kopia)")
