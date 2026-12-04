# Narzędzia do produkcji filmu dokumentalnego (proces v26)

Zestaw skryptów bez modelu oraz wywołań Gemini (`agy-run.sh`) do zautomatyzowania researchu, weryfikacji źródeł, pobierania materiałów, kontroli jakości i podglądu timeline'u filmu dokumentalnego na YouTube.

**Pomocniczy runner:** `agy-run.sh <folder> <model> [prompt.md] [wynik.md]` — uruchamia `agy` w podanym folderze roboczym (ponawia do 3 razy przy błędach startu), czyta `<prompt.md>`, zapisuje `<wynik.md>`, `log.txt` i `err.txt`.

## Zanim zaczniesz (pełny zestaw)

- `pip install -r narzedzia/wideo/requirements.txt` i programy z nagłówka tego pliku.
- Render domyślnie na GPU AMD (`h264_amf`). Bez AMD: `FILM_GPU=0` i enkoder `libx264`.
- Plansze: Twoja marka w `MARKA_DIR` (`czcionka.ttf`, `awatar.jpg`, `dzwiek/` z plikami jak w `DZW` w `plansza/plansza.py`) i nazwa w `MARKA_NAPIS`.
- Test zgodności (04.12): `render/shorty_z_nagran.py` z repo daje plik bajt w bajt taki sam jak silnik autora, a dźwięk zgadza się z opublikowanym shortem. Plansze: obraz i dźwięk identyczne.

## Ustawienia filmu

Skrypty korzystające z `film.json` przyjmują `--film <folder filmu>` lub zmienną `FILM_DIR`. Flaga ma pierwszeństwo. Bez obu skrypt kończy się komunikatem. Ścieżki względne w JSON liczą się od katalogu tego pliku. Argumenty wskazujące osobne pliki wejścia i wyjścia są względne wobec katalogu wywołania.

| Pole | Zawartość |
| --- | --- |
| `bohater`, `bohater_dopelniacz`, `bohater_miejscownik` | Imię i nazwisko w trzech formach, np. „Elon Musk”, „Elona Muska”, „Elonie Musku”. Opcjonalne `bohater_dopelniacz_krotki` i `swiadkowie` uzupełniają prompt o momenty. |
| `slowa_kluczowe`, `slowa_kluczowe_pelne` | Listy fraz filtra tytułów, bez rozróżniania wielkości liter. Druga, opcjonalna lista dopasowuje frazy na granicach słów. |
| `folder_filmu` | Katalog danych filmu. Wpisz `"."`, jeśli plik leży w jego katalogu głównym. |
| `yt_dlp`, `codex_exe`, `codex_model` | Ścieżki do plików wykonywalnych i model Codexa. Krok 2 uruchamia Codexa z effort `medium` i sandboxem `danger-full-access`. |
| `port_timeline`, `klucz_timeline` | Port lokalnego timeline’u i opcjonalny klucz zapisów przeglądarki. |
| `grafiki` | Opcjonalne dane kart postaci i ilustracji. `grafiki.karty` mapuje klucz epoki na parę `[opis, czy_kotwica]`. |
| `temat_filmu`, `dlugosc_filmu`, `opis_okresu`, `glos_momentow` | Opcjonalne (27.11), dla filmu o temacie zamiast o osobie: fraza po „filmu dokumentalnego” (domyślnie „o <miejscownik>”), długość w prompcie (domyślnie „40–60 min”), „okres N <opis_okresu>” w momentach (domyślnie „życia <dopełniacz>”), czyje zdania szukają momenty (domyślnie „samego <dopełniacz krótki>”). |
| `gemini_research_model`, `liczba_okresow` | Opcjonalne (27.11): krok 2 puszcza wszystkie okresy jednym modelem Gemini (po 3 naraz) zamiast Neon + Hydrogen High; liczba okresów domyślnie 8. `braki.sh` bierze model z env `MODEL`. |
| `klipy_do_synchronizacji`, `porownaj_klip_synchronizacji` | Opcjonalne identyfikatory klipów dla kontroli synchronizacji czołówki. |

Przykłady suchej próby z katalogu repo (`moje/film` to Twój folder filmu):

```bash
bash narzedzia/wideo/research/krok2.sh --film moje/film --dry-run gemini 1
bash narzedzia/wideo/research/krok2.sh --film moje/film --dry-run codex 1
python narzedzia/wideo/research/transkrypty.py --film moje/film --tylko-filtr wyniki.jsonl
```

Krok 2 wymaga opisu wybranego okresu w `02-research/okresy/`. Format wyniku czyta z `narzedzia/format-wyniku.md` filmu, a gdy pliku jeszcze nie ma, używa wzoru z zestawu.

## Kolejność użycia w filmie

### 1. Research
- `research/krok2.sh` — równoległy research okresami (Gemini + Codex); czyta w katalogu wybranego filmu `02-research/okresy/okres-N.md` i `narzedzia/format-wyniku.md`, zapisuje `02-research/<narzedzie>/okres-N/wynik.md` i `postep.md`.
- `research/argon.sh` — pojedynczy przebieg Gemini Argon dla okresu `$1`; czyta w katalogu wybranego filmu `gemini-neon/okres-$1/prompt.md`, zapisuje `gemini-argon/okres-$1/wynik.md`.
- `research/ytszukaj.py` — wyszukuje filmy na YT przez `yt-dlp`; dowolny folder, czyta `hasla.txt`, zapisuje `wynik.jsonl`.
- `research/transkrypty.py` — filtruje wyniki `yt-dlp` i pobiera transkrypty (`yt-transkrypcja/.venv`); dowolny folder, czyta `wyniki.jsonl`, zapisuje `transkrypty/<id>.md` i `filtr.json`.
- `research/momenty.sh` — Gemini wybiera mocne momenty z transkryptów YT; czyta w katalogu wybranego filmu `yt-dlp/transkrypty/*.md` i `okres-N.md`, zapisuje `gemini-momenty/okres-N/wynik.md`.
- `research/braki.sh` — krok 4a: Gemini Neon szuka brakujących zdjęć/nagrań w 2 połowach; czyta w katalogu wybranego filmu `braki-gemini/lista.txt`, zapisuje `braki-gemini/okres-{1,2}/wynik.md`.

### 2. Sprawdzenie
- `research/rozwin-linki.py` — rozwija przekierowania Gemini (`grounding-api-redirect`); dowolny folder, nadpisuje podane pliki (kopia `.przed-rozwinieciem`) i zapisuje `linki-rozwiniete.json`.
- `research/linkcheck.py` — sprawdza statusy HTTP linków `[...](http...)` w pliku Markdown; dowolny folder, czyta `<src>`, zapisuje `<out>` (`OK`/`NIEZNANY`/`MARTWY`).
- `research/sprawdz.py` — scala `wynik.md`, sprawdza linki, powtórki URL i cytaty w transkryptach YT (`yt-transkrypcja/.venv`); z podfolderu filmu, czyta `02-research/*/okres-*/wynik.md`, zapisuje `02-research/wszystko.jsonl`.

### 3. Łączenie
- `materialy/powtorki.py` — wykrywa duplikaty obrazów po treści (`dHash 16x16`); dowolny folder, czyta obrazy z podanych folderów, zapisuje `wyjscie.json`.

### 4. Materiały i zamiany
- `materialy/biblioteka.py` (wersja 2, 27.11) — wspólna biblioteka źródeł `biblioteka-materialow/<film>/` (albo `$BIBLIOTEKA_DIR`) z indeksem `indeks.jsonl` (proces wspólny W9). Przed pobraniem `url <adres>` albo `szukaj <fraza>`, pobieraj tylko braki; po publikacji `dodaj <plik.jsonl>` (autor i źródło obowiązkowo) i przeniesienie plików, w folderze filmu łącze; `stan` = liczby i rozmiar. Łącze usuwaj jako łącze (`cmd /c rmdir <łącze>`), nigdy rekurencyjnie.
- **Skrypty pobierające sprawdzają bibliotekę same** (`pobierz-4a`, `wikimedia-4b`, `gemini-kandydaci`, `klipy-4b`, `klipy-calosc`, `klipy-hd`, `podglad-360`): źródło jest → plik z biblioteki i „z biblioteki” w logu; brak wpisu albo pliku na dysku → pobierają jak dotąd. Nagranie liczy się tylko CAŁE (długość jak `dlugosc_s`; wycinki pomijane) i w wystarczającej jakości (`klipy-4b` 720p, `klipy-hd` 1080p, `klipy-calosc` jak `KLIPY_H`, nie więcej niż ma oryginał). Kopia, nie łącze. Zdjęcia nie są brane ze stykówek ani podglądów. Adres poza YouTube porównywany w całości. Import: `biblioteka.znajdz(url)`, `wideo(url, min_wys)`, `obraz(url)`, `wez(src, cel)`. Test: `python -I -X utf8 materialy/test_biblioteka.py`.
- `materialy/pobierz-4a.py` — pobiera `mat` i `alt` z `sceny.json` (PDF renderuje do PNG); z podfolderu filmu, czyta `sceny.json` i `materialy.json`, zapisuje `02-research/pliki/<id>.<ext>` i `meta-4a.json`.
- `materialy/wikimedia-4b.py` — pobiera brakujące obrazy z Commons przez API (`iiurlwidth=1920`); z podfolderu filmu, czyta `sceny.json` i `materialy.json`, zapisuje pliki do `02-research/pliki/` i `meta-4a.json`.
- `materialy/gemini-kandydaci.py` — wczytuje `wynik.md` (braki 4b) i pobiera pliki spoza Wikimedii; z podfolderu filmu, czyta `braki-4b/okres-1/wynik.md` i `materialy.json`, zapisuje `mapa.json`, `meta-4b.json`, `pliki/g4b-*` i aktualizuje `materialy.json`.
- `materialy/pomiar-4a.py` — mierzy rozdzielczość i ostrość (Laplasjan) pobranych plików; z podfolderu filmu, czyta `meta-4a.json`, aktualizuje `materialy.json` i `sceny.json` (kopie `*.przed-4a`).
- `materialy/pomiar-4b.py` — mierzy nowe pliki (`meta-4a`+`meta-4b`), podmienia `mat<->alt` i dobiera kandydatów z `mapa.json`; z podfolderu filmu, czyta `meta-*.json` i `mapa.json`, aktualizuje `materialy.json` i `sceny.json` (tylko z `--zapisz`).
- `materialy/braki-wybor-4a.py` — wybiera najlepszego kandydata `b-*` do `mat` (stary `mat` -> `alt`); z podfolderu filmu, czyta `materialy.json` i `sceny.json`, zapisuje `sceny.json`.
- `materialy/czas-4b.py` — pilnuje zasady „brak współczesnego zdjęcia w przeszłości”; z podfolderu filmu, czyta `sceny.json` i `materialy.json`, zapisuje `sceny.json` (tylko z `--zapisz`).
- `materialy/zamiany-przygotuj.py` — czyta `materialy.json`, `sceny.json` i wskazane `znaki.json`. Zapisuje `zamiany-prompt.md`, `sceny-ze-znakiem.json` i `pula.json` w folderze zadania.
- `materialy/zamiany-naloz.py` — nakłada `zamiany.json` od Gemini na `sceny.json`; z folderu `film/`, czyta `<zamiany.json>` i `sceny.json`, zapisuje `sceny.json` (kopia `sceny.przed-<nazwa>.json`).

### 5. Kontrola wzrokowa
- `materialy/podglad-360.py` i `materialy/stykowki-wideo.py` — podglądy wideo i siatki z czasami, z manifestu filmu. Szczegóły i wersje w [karcie narzędzi](materialy/podglad-360.md).
- `materialy/stykowki.py` — składa siatki 4×3 ze zdjęć `mat`/`alt` do przeglądu znaków wodnych; z folderu `film/`, czyta `materialy.json` i `sceny.json`, zapisuje `<folder_wyjścia>/arkusz-NN.jpg`.

### 6. Klipy
- `materialy/klipy-4b.py` — pobiera wycinki wideo z YT (720p, `--download-sections`); czyta w katalogu wybranego filmu `sceny.json`, zapisuje `05-timeline/klipy/<nr>.mp4` i `stan-4b.json`.

### 7. Timeline
- `timeline/paulina.ps1` — generuje głos TTS Windows (Paulina) przez `ffmpeg`; z `timeline/`, czyta `../04-scenariusz/sceny.json`, zapisuje `glos/<nr>.mp3`.
- `timeline/gen-timeline.py` — czyta `sceny.json`, `scenariusz.md` i `materialy.json`. Zapisuje `timeline.html` i `oryginaly.json` w `05-timeline/` wybranego filmu. Czasy bierze z `ffprobe`.
- `timeline/serwer.py` — lokalny serwer timeline’u na porcie z `film.json` (`/wybory`, `/oryginal/<id>`, obsługa `Range`). Czyta `oryginaly.json` i zapisuje `wybory.json` w `05-timeline/` wybranego filmu.
- `timeline/start.ps1` — uruchamia serwer w tle i otwiera timeline wybranego filmu. Flaga `--adres` wypisuje adres bez uruchamiania serwera.

## Paczka publikacji: wzór (27.11)
Wzorem paczki jest `wzor-paczki/` (nowy film bierze z niego kopię):
- opis edytowalny na stronie oceny, zapisywany w `wybor.json` (`ocena.html` + `serwer.py`);
- `/wybory` zwraca domyślny tytuł (pierwszy z `paczka.json`), gdy właściciel go nie zmienił;
- ETag liczony z pliku `wybor.json`, nie z odpowiedzi;
- „Otwórz na YouTube” przekazuje port serwera do rozszerzenia (`podglad-youtube/README.md`);
- testy `test_*.py`.

## Poprawki po filmie GTA 6 (28.11)
- **Transkrypty z YouTube** (`research/transkrypty.py`, `yt_pobieranie.py`, `audio-whisper.py`): losowa przerwa przed KAŻDYM pobraniem, też pierwszym (`--przerwa MIN-MAX`, domyślnie 6-14 s, albo env `TRANSKRYPT_PRZERWA`). Blokada (429, „Sign in to confirm”, IpBlocked) = koniec ponowień napisów; reszta filmów idzie do `do-whispera.txt` i do `audio-whisper.py` (dźwięk bez logowania i cookies, lokalny faster-whisper `large-v3-turbo`; python z faster-whisper, np. systemowy, env `WHISPER_PYTHON`). Gdy zablokowany jest też dźwięk (kod 2), lista zostaje na później. `--bez-whispera` = tylko lista. Test: `python -I -X utf8 research/test_yt_pobieranie.py`.
- **Antigravity bez okna (`agy -p`)**: odmawia `write_file` poza folderem roboczym. Dodaj regułę `write_file(<folder repo>)` w `~/.gemini/config/config.json` (`userSettings.globalPermissionGrants.allow`). Bez `--sandbox`.
- **Wzór serwera strony oceny paczki**: `wzor-paczki/serwer.py` (+ `test_serwer.py`): lista plików miniaturek liczona z `paczka.json` przy każdym żądaniu (nowe miniaturki bez restartu), te same zabezpieczenia ścieżek. Zmień tylko `PREFIKS`, port i ścieżkę filmu. Reszta wzoru (strona `ocena.html`, `paczka.py`) też w `wzor-paczki/`.
- **Kontrola tempa**: punkt e) w `render/kontrola-tempa.py` (`render/karty_naglowkow.py`): karty z nagłówkami artykułów (beżowa karta) najwyżej 4 s każda i 1 na 30 s w rozdziale; blokuje render. Wyłączenie: `KARTY_LIMIT_S = None` w konfiguracji rozdziału albo env `KARTY_BEZ_LIMITU=1`. Test: `render/test_karty_naglowkow.py`. Limit pochodzi z briefu GTA 6; w procesie filmów (vault) go nie ma.
- **Poziomy muzyki w miksie**: `render/miks_sciezki.py` (`POZIOMY_MUZYKI`: hook -5 dB, reszta -2 dB, przejście 1 s; flagi, env `MUZYKA_*`, pole `miks` w `film.json`) i `render/hook_ciszej.py --film <folder>` (podmiana dźwięku w gotowym filmie). Test: `render/test_miks_muzyki.py`. `sklej.py` filmów (kopia z GTA 6) sam tych poziomów nie stosuje: po sklejeniu uruchom `hook_ciszej.py`.

## Pułapki
- **Wikimedia 429 i szerokości:** oryginały z `upload.wikimedia.org` dostają HTTP 429; `wikimedia-4b.py` pobiera przez API `thumb.wikimedia.org` wyłącznie standardowe szerokości (`120, 250, 330, 500, 960, 1280, 1920`).
- **YouTube wolno i z blokadą:** `klipy-4b.py` robi 20 s przerwy między klipami i przerywa od razu przy błędzie `Sign in`/`bot`; `sprawdz.py` śpi 8 s przy pobieraniu transkryptu i przerywa przy `IpBlocked`/`RequestBlocked`.
- **Praca `agy` na plikach:** agenty w `krok2.sh` i `format-wyniku.md` mają zakaz uruchamiania poleceń terminala (nie odpalają skryptów zapisujących pliki); `agy-run.sh` ponawia start do 3 razy przy błędach `"empty conversation id"` lub `404`.
- **Linki Gemini:** `agy` zwraca przekierowania `vertexaisearch.cloud.google.com/grounding-api-redirect/...` — przed weryfikacją i pobieraniem trzeba je rozwinąć przez `rozwin-linki.py`.
- **Domyślne tryby „na sucho”:** `pomiar-4a.py` nie zamienia `mat<->alt` bez flagi `--zamieniaj` (by nie cofać wyborów użytkownika), a `pomiar-4b.py` oraz `czas-4b.py` nie zapisują zmian bez `--zapisz`.

## proces-lint.py (22.11)
Kontrola procesów wideo w vaulcie (część wspólna `proces-wideo-wspolny.md` + procesy formatów): wersja bazy (`requires`), odwołania „patrz Wn” / „Zastępuje Wn”, sekcja wyjątków, zdania skopiowane z bazy. `python proces-lint.py` = raport. `--hook` = tryb hooka PostToolUse w `~/.claude/settings.json` (działa tylko po zmianie pliku procesu; błąd → stderr + kod 2).

## kontrola-ujec.py (28.11)
Kontrola kamery shorta 3D (AI-balls) przed renderem: `python kontrola-ujec.py <pozycje.json>` (kamera z każdej klatki, `_kam`, zapisuje `ai-balls/test-3d/film.py`). Błąd: przejazd kamery zamiast twardego cięcia, ujęcie < 1,5 s (uwaga < 1,8 s; ostatnie min. 0,8 s), cięcie na prawie ten sam kadr; wtedy kod 1. `film.py` uruchamia ją sam przed renderem całości i przy błędzie nie renderuje.

## render/ (silnik filmu, 22.11)
Kopia silnika z filmu o Jobsie (`film.py`, `odcinki.py`, `przyg.py`, `gpu.py` …). Przed każdym renderem `film.py` sam uruchamia dwie kontrole, które **wstrzymują render**:
- `kontrola-tempa.py`: mapy, klipy bez nakładek, osoby przedstawione (proces filmów v32);
- kontrola warstw: `przyg.py` zapisuje obok warstwy `<nr>_tlo.zrodla.json` (źródła + czas); warstwa używana w scenach bez tego zapisu albo starsza niż jej obraz źródłowy = stop, uruchom `przygotuj.py` rozdziału (v35, po H14 z długimi włosami w teście Jobsa).

`render/shorty_z_nagran.py` (wersja 1, 27.11): shorty z nagrań gotowego filmu, ustawienia w `08-shorty/shorty.json` filmu. Karta: `render/README.md`. `render/luki_glosu.py`: hook bez luk w głosie (w `kontrola-tempa.py`).

## Wspólny folder muzyki: `muzyka/` (własna, nie w repo)
Kopie utworów z filmów o Musku, Jobsie i robotach, bez duplikatów (53). Nowy film najpierw szuka tutaj, potem pobiera z biblioteki.
- `lista.json`: `plik`, `tytul`, `wykonawca`, `zrodlo` (YouTube Audio Library), `licencja`, `opis_z_wyboru` (dlaczego wybrany, z `wybor.json`, wg rozdziału: to czytaj najpierw), `nastroj_gemini`, `gatunek` (z wyszukiwania Gemini, niesprawdzone; null = brak), `tempo` (null: nigdzie nie zmierzone), `puls_nisko` / `puls_gora` (dudnienie i perkusja, jak `materialy/muzyka-puls.py`; mniej = spokojniej), `dlugosc_s`, `uzyty_w` (wg `wybor.json` filmów i shortów robotów).
- Licencja „do sprawdzenia” = sprawdź w bibliotece, czy wymaga podpisu. Impact Prelude (Kevin MacLeod): CC BY 4.0, podpis w opisie.
- Nowy utwór: plik `Tytuł - Wykonawca.mp3` + wpis w `lista.json`; po filmie dopisz `uzyty_w`. Oryginałów w filmach nie przenosimy.

## nagrywarka-lektor/ (v1.2, 28.11.2026; własne repo git w folderze)
Nagrywanie kwestii gospodarza segmentami (segment = jego kolejne zdania bez innej sceny pomiędzy). Ekran: zdania segmentu, obraz zdania pod myszą, wskazówka tonu, poprzednia scena z odsłuchem. Spacja = nagraj/stop, Enter = dalej, ←/→ segment, ↑/↓ zdanie, M = znacznik pomyłki.
- Start: `python nagrywarka-lektor/serwer.py <folder filmu>` → http://127.0.0.1:8814/ (`--port N`, `--nagrania DIR` do testów). Może być też plik tekstu z `[id]` na końcu zdań.
- Numery scen z kropką (`1.04`): id w nagrywarce i nazwy nagrań z myślnikiem (`1-04`, `[1.04]` w tekście też działa); głos, klipy i ilustracje produkcji szuka pod `1.04`. Segment, który ma już nagrania, zostaje w tamtym podziale (np. 4-14…4-18 filmu o robotach, nagrane przed v1.1 osobno). `materialy.json` może być listą albo `{pozycje}`.
- Na start (raz dziennie) lista „Przed nagraniem”: łyk wody, rozgrzewka, próba mikrofonu, tło 15 s, stan rozbiegu (wyłączysz w ⋯); „Pomiń” zamyka, potem w ⋯. Wersja w ⋯ i `WERSJA` w `serwer.py`; historia wersji: vault `business/social-media/narzedzia-wideo/2026-11-23-nagrywarka-lektora.md` (po ingest: strona narzędzia).
- Do filmu idzie najnowsza wersja każdego zdania. „nie nagrane” = zdanie bez żadnej wersji, liczba = wersje (klik: odsłuch każdej wersji, wybór innej, ✕ usuwa tę wersję zdania; nagranie bez zdań idzie do kosza). Odsłuch = cały segment złożony jak w filmie, z podświetlaniem zdań. „pliki” (zwinięte): spis nagrań, ★ wzorzec, ✕ usuń.
- Po nagraniu: „słychać zdania 1–2 z 5” + ✓ przy zdaniach (transkrypcja w tle, najnowsze nagranie liczone pierwsze) i „Pickup od zdania N”, gdy jakiegoś zdania brak. Złe nagranie: „Wyrzuć” w trakcie, „Usuń” po nagraniu, ✕ w „pliki” → `nagrania/kosz/` z opisem skąd (wybory zdań i wzorzec do przywrócenia), „Cofnij” przywraca. Usunięcie `<segment>.wav` przemianowuje najnowsze starsze ujęcie na `<segment>.wav`.
- Klik w numer segmentu u góry = lista segmentów ze stanem. Wskazówka tonu zawsze nad zdaniem. Nagranie od początku: rozbieg z końcówki poprzedniej sceny (menu ⋯ wł./wył., „Przerwij” albo spacja). Po nagraniu Whisper large-v3-turbo (lokalnie, z podpowiedzią tekstu) liczy czasy zdań i porównuje słowa: „słowa?” = brak ≥2 kolejnych słów skryptu.
- „Pickup” przy zdaniu: rozbieg (końcówka poprzedniego zdania), potem nagranie od tego zdania, przerwane w dowolnym miejscu. Które zdania są w nagraniu: lokalny faster-whisper large-v3-turbo w tle (na tym komputerze, bez internetu i limitów; ~6 s krótkie ujęcie, ~20 s 1,5 min).
- Pliki w `06-produkcja/nagranie/nagrania/`: `<segment>.wav` (+ `.1.wav`…), pickupy `<segment>.od-<id>.wav`, opis ujęcia `<plik>.json`, `tlo.wav`, `stan.json` (wybrane wersje zdań, wzorzec), `tekst-zmiany.json` (edycje), `montaz.json` (dla agenta: co z czego składać), `segmenty.json` (dawny format). `kosz/` (usunięte ujęcia). WAV mono 48 kHz 24 bit bez obróbki, nic nie znika z dysku.
- Pasek u góry: tytuł segmentu (klik = lista segmentów z uwagami: brak zdań, słowa?, przester, zmienione; kropka przy tytule = coś do sprawdzenia) i ⋯: rozgrzewka, próba mikrofonu, tło 15 s (kropka = brak tła), wzorzec, rozbieg. ↺ przy zmienionym zdaniu przywraca oryginał.
- Znaczniki w tekście: `/` pauza, `**akcent**`, `{wymowa}` (w `montaz.json` tekst bez znaczników). Liczby cyframi na ekranie: `nagranie/tekst-cyfry.json`.
- Wskazówki tonu: `python nagrywarka-lektor/wskazowki.py <folder filmu>` (agy) → `nagranie/wskazowki.json` (intencja, nie przymiotnik); przejrzyj.
- Research metod (Codex + Gemini, 23.11): `nagrywarka-lektor/research/wnioski.md`.

### Tryb „wolny komentarz do wideo” (v1.2, RoboNews)
Bez tekstu: na ekranie gra scena ze wstępnego montażu, lektor mówi o niej swobodnie. Kod: `komentarz.py` + `komentarz.html` (tryb skryptu bez zmian).
- Start: `python nagrywarka-lektor/serwer.py <lista scen .json>` → http://127.0.0.1:8814/ (`--port N`, `--nagrania DIR`). Plik `.json` włącza ten tryb. Port zajęty (także przez inne narzędzie, np. Choice na 8820) = serwer nie startuje i prosi o `--port`.
- Lista scen: `{"tytul", "slownik": [nazwy dla transkrypcji], "sceny": [{"id", "tytul", "wideo", "od"?, "do"?, "notatka"?}]}` albo sama lista; `wideo` względem pliku listy (MP4/WebM, H.264 albo AV1); jeden plik na scenę albo wspólny montaż z `od`/`do` w s. Przyjmuje też `nr`, `plik`/`klip`, `temat`, `punkty`; inne pola pomija. `"rola": "cytat"` albo `"bez_nagrania": true` = scena z oryginalnym dźwiękiem: tylko posłuchaj (spacja/klik), bez nagrania, montaż nie kładzie na nią głosu. `{wymowa}` w notatce jak w trybie skryptu. Opcjonalnie `"nagrania"`: folder nagrań względem listy.
- Nagraj (spacja): wideo rusza razem z nagraniem, wyciszone (dźwięk wideo w ⋯, tylko w słuchawkach); klik w wideo = pauza/wznów; po końcu sceny mówi się dalej, stop kończy. Przed nagraniem klik w wideo = obejrzyj z dźwiękiem. M = pomyłka, ←/→ scena, Enter = dalej.
- Kilka podejść na scenę, do filmu idzie najnowsze (kropka w „podejścia” wybiera inne, ✕ do kosza, „Cofnij”). Odsłuch = nagranie z wideo w tym samym rytmie (start, pauzy, koniec). Po nagraniu transkrypt na ekranie (Whisper large-v3-turbo lokalnie, ~15 s na 30 s mowy).
- Pliki w `nagrania/` obok listy (lista w `<odcinek>/04-scenariusz/` → `<odcinek>/06-produkcja/nagranie/nagrania/`): `<id>.wav` (+ `.1.wav`…), `<id>.wav.json` (transkrypt: zdania i słowa z czasami, zdarzenia wideo `[s nagrania, s sceny, start|pauza|wznow|koniec]`), `tlo.wav`, `stan.json`, `kosz/`, `komentarz.json` (dla montażu: podejście, `mowa_od`/`mowa_do`, długość mowy i sceny, tekst, fragmenty i słowa), `transkrypt.md` (cały odcinek do czytania).

## plansza/ (plansze kanału)
Twoja marka: `MARKA_DIR` (czcionka.ttf, awatar.jpg, dzwiek/) i `MARKA_NAPIS`. Trzy plansze do każdego filmu (proces filmów v48). Obraz MP4 1920×1080 25 kl./s bez dźwięku (h264_amf) + WAV 48 kHz tej samej długości + plan czasów JSON; dźwięk i obraz z jednego planu (W11).
- Start i koniec: `python plansza/eksport_final.py <tlo-start.png> <tlo-koniec.png> <folder> [--z-czerni 0.4]`. Start idzie zaraz po hooku (proces v49): tło startu = 1. ujęcie rozdziału 1 po jego rozjaśnieniu (bez napisów), `--z-czerni 0.4`, gdy hook kończy się wyciemnieniem; rozdział 1 rusza od następnej klatki. Tło końca = ostatnie ujęcie filmu.
- Środek (prośba o komentarz): `python plansza/plansza_srodek.py <glos.wav> <folder> --wariant pauza_plynna --komentarz S --koniec-mowy S --tlo-film <klatka_stopu.png> --klip <czysty klip sceny> --klip-od N --klip-do N --dzwiek-od S --film <film> [--przed S --po S]`. Głos: nagranie z nagrywarki, docięte i obrobione łańcuchem `glos/podziel-segmenty.py` (`obrob_klip`). Czasy słów z Whispera bez podpowiedzi. `--klip-od` = klatka czystego klipu w chwili startu planszy (dopasuj klatki filmu do klipu), `--dzwiek-od` = ten sam czas w filmie (końcówka słowa idzie do WAV planszy).
- Podglądy wariantów (do oceny): `plansza.py`, `plansza_wyjscia.py`; dźwięki: `dzwiek/` (`generuj.py` ElevenLabs, `wydluz.py` pogłos). Strony ocen: `podglad/plansze-*.html`.
