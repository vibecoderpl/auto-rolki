# Klocki: wejście i wyjście

Każdy etap czyta i zapisuje pliki w folderze roboczym rolki (`praca/<nazwa>/`). Klocek nie wie nic o innych klockach, zna tylko te pliki.

## Jak dodać klocek

**W Pythonie:** utwórz `harness/blocks/<etap>/<nazwa>.py`:

```python
def run(ctx):
    # ctx.work     folder roboczy (Path)
    # ctx.topic    folder tematu (temat.json, scenariusz.json)
    # ctx.cfg      sekcja [<etap>] z configu
    # ctx.settings sekcja [format]: reguły formatu
    # ctx.all      cały config
    ...
```

Potem w profilu ustaw `[bloki] <etap> = "<nazwa>"`.

**Dowolny program:** `[bloki] obrazy = "cmd:python moj.py"`. Program uruchamia się w folderze roboczym i dostaje w env:
- `HARNESS_WORK`;
- `HARNESS_TOPIC`;
- `HARNESS_CFG`: JSON w postaci `{cfg, format}`.

Kod różny od 0 oznacza błąd.

Klucze API klocek czyta ze zmiennych środowiskowych. W configu jest tylko nazwa zmiennej, np. `api_key_env = "ELEVENLABS_API_KEY"`.

## Pliki

| Etap | Czyta | Zapisuje |
|---|---|---|
| research | `temat.json` | `research.json` |
| scenariusz | `research.json`, `temat.json`, opcjonalnie `<temat>/scenariusz.json` | `scenariusz.json` |
| obrazy | `scenariusz.json` | `obrazy/<id>.png`, `obrazy.json` |
| glos | `scenariusz.json` | `glos/<id>.wav`, `glos.json` |
| montaz | `scenariusz.json`, `obrazy.json`, `glos.json` | `rolka.mp4`, `montaz.json`, `audio.wav` |
| kontrola | `rolka.mp4`, `montaz.json` | `kontrola.json` (błąd = kod ≠ 0) |
| publikacja | `rolka.mp4`, `kontrola.json`, `scenariusz.json` | `wynik/<tytul>.mp4`, `wynik/<tytul>.txt` |

### temat.json
```json
{"tytul": "…", "temat": "…", "jezyk": "pl",
 "fakty": [{"tekst": "…", "zrodlo": "https://…", "haslo": "opcjonalne słowo na obraz"}]}
```

### scenariusz.json
```json
{"tytul": "…", "opis": "…", "tagi": ["…"],
 "sceny": [{"id": "s01", "tekst": "4–6 słów lektora", "obraz": {"haslo": "SŁOWO", "opis": "co ma być na obrazie"}}]}
```

Jedna scena to jedno ujęcie (1,5–3 s). Pierwsza scena to najmocniejsze zdanie. Ostatnia to puenta.

### obrazy.json
`{"obrazy": [{"id": "s01", "plik": "obrazy/s01.png"}]}`. Obraz ma kadr formatu × `oversize` (zapas na ruch kamery).

### glos.json
`{"sceny": [{"id": "s01", "plik": "glos/s01.wav", "dlugosc_s": 2.1, "slowa": [{"w": "Niebo", "t0": 0.0, "t1": 0.4}]}]}`. Plik WAV: mono, 16 bit. Czasy słów są względne wobec początku sceny.

### montaz.json
`{"dlugosc_s", "fps", "ujecia": [{"id", "od", "do"}], "napisy": [{"od", "do", "slowa"}], "mowa": {"pierwsze_slowo_s", "ostatnie_slowo_s"}}`

### kontrola.json
`{"ok": true, "bledy": [], "ostrzezenia": [], "liczby": {…}}`
