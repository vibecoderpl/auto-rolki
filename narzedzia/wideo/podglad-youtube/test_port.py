"""Sprawdza, czy jedyny literal portu w rozszerzeniu to ustawienie domyślne."""
import json
import re
from pathlib import Path


KATALOG = Path(__file__).resolve().parent
DOMYSLNY = "const DOMYSLNY_PORT = 8798;"
PORT_W_ADRESIE = re.compile(r"(?:127\.0\.0\.1|localhost|\[::1\]):\d+", re.IGNORECASE)
PORT_FILMU = re.compile(r"\b(?:8797|8798)\b")

assert json.loads((KATALOG / "manifest.json").read_text(encoding="utf-8"))["host_permissions"] == ["http://127.0.0.1/*"]
for plik in KATALOG.rglob("*"):
    if plik.suffix not in {".js", ".html", ".json", ".css"}:
        continue
    kod = plik.read_text(encoding="utf-8")
    if plik.name == "ustawienia.js":
        assert kod.splitlines().count(DOMYSLNY) == 1
        kod = kod.replace(DOMYSLNY, "", 1)
    assert not PORT_W_ADRESIE.search(kod), plik.name
    assert not PORT_FILMU.search(kod), plik.name

print("OK: porty filmów poza kodem, jedna wartość domyślna")
