"""Generuje prompty kart postaci + kolejki. python -X utf8 karta.py"""
from pathlib import Path
import sys
for _parent in Path(__file__).resolve().parents:
    _narzedzia = _parent if _parent.name == "narzedzia-wideo" else _parent / "narzedzia-wideo"
    if (_narzedzia / "film_ustawienia.py").is_file():
        sys.path.insert(0, str(_narzedzia))
        break
from film_ustawienia import wczytaj
USTAWIENIA, args = wczytaj(sys.argv[1:])
D = USTAWIENIA["folder_filmu"] / "06-produkcja/wspolne"
GRAFIKI = USTAWIENIA.get("grafiki", {})
EP = GRAFIKI.get("karty", {})
kotwice = [k for k, (_, kotwica) in EP.items() if kotwica]
if len(kotwice) != 1:
    raise SystemExit("Wpisz grafiki.karty w film.json i oznacz dokładnie jedną epokę jako kotwicę")
KOTWICA = kotwice[0]
for folder in ("prompty", "kolejki", "karta"):
    (D / folder).mkdir(parents=True, exist_ok=True)
P1 = (f"Nowe zadanie (film o {USTAWIENIA['bohater_miejscownik']}, produkcja). NIE uruchamiaj komend w terminalu i NIE zapisuj plików. Wygeneruj DOKŁADNIE JEDEN obraz narzędziem do obrazów: "
      "POJEDYNCZY obraz 16:9 na cały kadr, bez planszy, siatki, ramek i marginesów. Na końcu odpowiedz jednym krótkim zdaniem.\n\n")
POZY = ("1) climbing out: from the waist up only, both hands pressing down on an invisible edge as if pulling himself up out of a hole; the figure ends in a straight horizontal cut at the waist;\n"
        "2) standing, full body, waving at the viewer with his right hand, smiling;\n"
        "3) standing, full body, pointing with his left arm stretched out to the right side of the image (viewer's right), looking that way, other hand in pocket;\n"
        "4) standing, full body, arms crossed, proud smile;\n"
        "5) standing, full body, both hands open in a small \"ta-da\" gesture.\n")
opis_kotwicy = " " + GRAFIKI["opis_kotwicy"] if GRAFIKI.get("opis_kotwicy") else ""
opis_postaci = GRAFIKI.get("opis_postaci_en", USTAWIENIA["bohater"])
for k, (opis, kotwica) in EP.items():
    if kotwica:
        ref = (f"Referencje: obraz 1 = arkusz póz INNEGO człowieka (rysunkowy Jensen). To WZÓR stylu rysunku, układu, skali i ręki rysownika. Narysuj teraz {USTAWIENIA['bohater_dopelniacz']} w tym samym stylu.\n\n")
    else:
        ref = (f"Referencje: obraz 1 = wzór stylu rysunku, układu i skali (arkusz innego człowieka). Obraz 2 = zatwierdzony arkusz rysunkowego {USTAWIENIA['bohater_dopelniacz']}{opis_kotwicy}: TA SAMA osoba (ta sama twarz, rysy, ta sama ręka rysownika), tylko w innej epoce i ubraniu.\n\n")
    t = (P1 + ref +
         f"Single 16:9 image on a perfectly flat, solid magenta #FF00FF background: no gradient, no floor, no shadow. Five poses of the SAME man ({opis_postaci}) drawn as a fine black ink crosshatched engraving, "
         "in exactly the drawing style of reference image 1 (black ink lines, white and light grey fill, the inside of the figure fully opaque, NO colour except the magenta background). "
         "Same layout as reference image 1: ONE horizontal row, evenly spaced, the same scale, wide magenta gaps, none touching or overlapping.\n"
         f"The man in this epoch: {opis}. A gentle recognisable likeness of {USTAWIENIA['bohater'].split()[-1]} as an illustration, not a photo copy and not a caricature.\n" + POZY +
         "No other objects, no text, no logos, no ground shadows, crisp edges against the magenta.\n")
    (D / "prompty" / f"karta-{k}.txt").write_text(t, encoding="utf-8", newline="\n")
anchor = D / f"karta/{KOTWICA}.png"; styl = D / "ref/styl-pozy.png"
(D / "kolejki/karta-0.txt").write_text(f"{D}/prompty/karta-{KOTWICA}.txt|{anchor}|{styl}\n", encoding="utf-8", newline="\n")
rest = [k for k in EP if k != KOTWICA]
for i in range(4):
    L = [f"{D}/prompty/karta-{k}.txt|{D}/karta/{k}.png|{styl}|{anchor}" for j, k in enumerate(rest) if j % 4 == i]
    (D / f"kolejki/karta-{i+1}.txt").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
