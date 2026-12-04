# Podgląd nagrań i stykówki

`podglad-360.py --film FOLDER` czyta `03-material/lista.jsonl`. Każdy wiersz zawiera `id`, `url`, `autor`, `opis` i `okres`. Opcjonalne pola obejmują `media_url`, gdy wydawca podaje publiczny adres strumienia, oraz `wys`, gdy wysokość ustalono wcześniej. Opcje `--lista` i `--zapas` wskazują inne manifesty. Pobrany podgląd ma maks. 360 px wysokości i zachowuje proporcje. Kodowanie korzysta z H.264 AMF.

Tryb `--audio` zapisuje WAV mono 16 kHz. Domyślny manifest to `03-material/kotwice-zrodla.jsonl` z dodatkowym polem `osoba`. `--limit` ustala maksymalną liczbę nagrań. Wyniki i błędy zapisują się przy każdym pliku w `meta.json` i `status.json`. Kolejne uruchomienie podejmuje pozycje bez wyniku. Bilibili obsługuj w jednej instancji dla projektu. Indywidualne platformy można odłożyć flagami `--bez-bilibili` i `--tylko-bilibili`.

`stykowki-wideo.py --film FOLDER` czyta metadane z `03-material/360/meta.json` i składa siatki 4 × 4 w `03-material/stykowki`. Pod każdą klatką umieszcza jej indeks pomnożony przez 2 s.

Przed pobraniem `podglad-360.py` sprawdza wspólną bibliotekę (`biblioteka.py`): całe nagranie stamtąd służy do zrobienia podglądu bez sieci („z biblioteki”).

## Wersje

- **1.1 (27.11.2026)** — najpierw wspólna biblioteka materiałów.
- **1.0 (27.11.2026)** — publiczne materiały, krótkie podglądy na GPU, pobieranie głosu, zachowanie informacji o wydawcy, stykówki z czasami i przerwa dla Bilibili po HTTP 412.
