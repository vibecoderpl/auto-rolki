"""Dane produkcji z folderu wskazanego przez film.json."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NARZEDZIA = Path(os.environ.get("WIDEO_NARZEDZIA") or Path(__file__).resolve().parents[1])  # <repo>/narzedzia/wideo
sys.path.insert(0, str(NARZEDZIA))
from film_ustawienia import wczytaj

USTAWIENIA, _ = wczytaj(["--film", str(ROOT)])
F = USTAWIENIA["folder_filmu"]

def czytaj(plik):
    return json.loads((F / plik).read_text(encoding="utf-8"))

SCENARIUSZ = {s["nr"]: s for s in czytaj("04-scenariusz/sceny.json")["sceny"]}
materialy = czytaj("02-research/materialy.json")
MAT = {s["id"]: s for s in materialy.get("materialy", materialy.get("pozycje", []))}
