"""Proby dzwieku planszy (ElevenLabs sound effects).
Uzycie: python generuj.py <folder_wyjscia> <proby.json> [KLUCZ_ENV]
proby.json: [{"id": "01", "etykieta": "...", "prompt": "...", "s": 3.0}, ...]
Klucz czytany ze zmiennej srodowiskowej (domyslnie ELEVENLABS_API_KEY), nigdy nie wypisywany.
Uwaga: plan free = tylko proby (brak licencji komercyjnej); finalny dzwiek z planu platnego.
"""
import json, os, sys, time, urllib.request, urllib.error
from pathlib import Path

def klucz(nazwa):
    k = os.environ.get(nazwa)
    if not k:
        sys.exit(f"Brak zmiennej {nazwa}")
    return k

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
proby = json.load(open(sys.argv[2], encoding="utf-8"))
k = klucz(sys.argv[3] if len(sys.argv) > 3 else "ELEVENLABS_API_KEY")
for p in proby:
    plik = out / f"{p['id']}.mp3"
    if plik.exists():
        print("jest", plik.name); continue
    body = json.dumps({"text": p["prompt"], "duration_seconds": p.get("s", 3.0), "prompt_influence": p.get("wplyw", 0.6)}).encode()
    req = urllib.request.Request("https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_192",
                                 data=body, headers={"xi-api-key": k, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            plik.write_bytes(r.read())
        print("ok", plik.name, flush=True)
    except urllib.error.HTTPError as e:
        print("blad", p["id"], e.code, e.read()[:300], flush=True)
    time.sleep(2)
json.dump(proby, open(out / "proby.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
