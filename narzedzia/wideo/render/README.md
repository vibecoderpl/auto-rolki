**Silnik filmu:** skopiuj `render/` do `<film>/06-produkcja/silnik/` i ustaw `WIDEO_NARZEDZIA=<repo>/narzedzia/wideo` oraz `WIDEO_RENDER=<repo>/narzedzia/wideo/render`. Pliki z dopiskiem PRZYKŁAD mają dane jednego filmu do podmiany.

Render filmu: silnik w film/06-produkcja/silnik (film.py: podpisy v22, klipy z ciętym dźwiękiem, klip=True, hook START/FADE_IN, render przez pliki tymczasowe).
klip_wytnij.py (cięcie klipu + przycięcie logo), klip_slowa.py (czasy słów klipu), przyg.py (warstwy: portret/foto_plaskie/ilustracja),
wzor_sceny_hook.py / wzor_sceny_rozdzial.py = wzory konfiguracji. Zlep: ffmpeg -f concat -c copy. Arkusz z mp4: ffmpeg -vf fps=1/1.5,scale=480:270,tile=5xN.

## kontrola-tempa.py (proces v32): render nie startuje bez niej
`python kontrola-tempa.py <katalog_silnika> <rozdzial>`; film.py woła ją sam przed renderem (`film.py <r> --tempo` = tylko kontrola). Kod 1 + lista naruszeń z czasem, gdy:
a) mapa stoi < 6 s albo pinezka/trasa < 4 s (kilka miejsc: każde 4 s do następnej pinezki); b) w klipie z wypowiedzią jest inne ujęcie, karta/odbitka/postać (dozwolony podpis i napis z tłumaczeniem) albo klip < 3 s; c) osoba bez przedstawienia przy pierwszym pojawieniu się (karta „Imię Nazwisko · rola” w chwili imienia albo słowo roli w tym/poprzednim zdaniu).
d) **Tylko rozdział `Hook` (27.11, `luki_glosu.py`):** głos (lektorka, gospodarz, klip z wypowiedzią) nie rusza w ciągu 0,2 s od pierwszej klatki albo milknie na dłużej niż 1 s, także na końcu. Muzyka, tło i sceny `cisza` to nie głos. **Wyjątek:** ujęcie muzyczne z `glos: "obraz"` w `04-scenariusz/sceny.json`: wideo z ruchem (nie zdjęcie, nie plansza, nie stopklatka), najwyżej 3,5 s, z głosem w scenie przed i po, a reszta ciszy w tej luce łącznie do 1 s. Zdjęcie albo plansza bez głosu blokuje zawsze. Ruch to zmiana klatek (najazd kamery na zdjęcie zapisany jako wideo przejdzie); pomiar energii, więc hałas wewnątrz klipu liczy się jak głos. W hooku klip może trwać od 2 s (v66). Test: `python -I -X utf8 test_luki_glosu.py`.
Nowy film woła skrypt z zestawu (przy kopiowaniu skryptu potrzebny też `luki_glosu.py`).
Konfiguracja scen musi zawierać `OSOBY = [dict(nazwa, tekst=[formy w tekście lektora], karta=słowo na karcie, rola=[słowa roli])]` i `IGNORUJ = [nazwy własne, które nie są osobami]` (każdy „Imię Nazwisko” spoza obu list to błąd). Wzory: wzor_sceny_hook.py, wzor_sceny_rozdzial.py.

## Render na GPU (W7)

`python odcinki.py <rozdz>` składa w OpenGL ujęcia 2.5D, mapy, plansze i cytaty. GPU nakłada karty i napisy, filtruje ziarno na kartach z FP64, oblicza winietę, wygaszenia i konwertuje klatkę na YUV420. CPU przygotowuje m.in. kafle, współrzędne kamery, tekstury napisów i klatek cytatów oraz miks audio. `FILM_GPU=0` wybiera składanie klatek na CPU. `shorty.py` składa klatki na CPU.

Na Windows `odcinki.py` przekazuje złożony obraz przez współdzieloną teksturę OpenGL/D3D11 do puli powierzchni NV12 AMF. RAM otrzymuje już skompresowane H.264. `FILM_TRANSPORT=auto` wybiera DX11 na Windows, a na innych platformach YUV420p. `FILM_TRANSPORT=yuv420p` lub `rgb24` pozwala rozpocząć od pozostałych ścieżek. Po błędzie cały odcinek jest ponawiany w kolejności DX11 → YUV420p → RGB24, z przyczyną w `RENDER TRANSPORT ZAPASOWY`. `film.py <rozdz>` zachowuje tryb pełnego strumienia RGB24.

Domyślnie dostępnych jest 7 miejsc na równoległe rendery. `FILM_RENDERY` zmienia ten limit dla renderów danego użytkownika. Każdy równoległy render wymaga osobnego katalogu rozdziału. Kolejka podaje przyczynę czekania w `RENDER KOLEJKA`. `FILM_PROC` ustawia liczbę workerów na render (domyślnie 3 z GPU, 6 z wyłączonym GPU).

### Log renderu GPU/CPU
`RENDER PODSUMOWANIE` podaje, ile nowych klatek złożyły OpenGL (`GPU`) i CPU (`CPU`). Procenty mają za podstawę nowe klatki. `cache` to klatki gotowych odcinków, `razem` to długość rozdziału, a `OpenGL` wskazuje kartę. `RENDER CPU` podaje przyczynę i zakres klatek od zera, z oboma końcami włącznie. W `odcinki.py` osobny wiersz `RENDER TRANSPORT PODSUMOWANIE` pokazuje, ile nowych klatek przeszło każdą drogą do kodera. Licznik `dx11` mierzy klatki przekazane do AMF bez odczytu obrazu do RAM.

## shorty_z_nagran.py: shorty z nagrań filmu (wersja 1, 27.11.2026)
Pionowy short 1080×1920 z kawałków gotowego filmu: obraz, głos i tło z rozdziałów, przyspieszenie, napisy ze słów, muzyka pod głosem, −14 LUFS, GPU (h264_amf). Pochodzi z filmu o robotach (`08-shorty/praca/robshort.py`). (`shorty.py` to inne, starsze narzędzie.)

`python shorty_z_nagran.py <numer> --film <folder z film.json> [--ustawienia plik.json] [--wynik plik.mp4]`

- Czyta (ścieżki od `folder_filmu` z `film.json`): `08-shorty/shorty.json`, `08-shorty/praca/slowa.json`, `06-produkcja/test/film-obraz.mp4`, `06-produkcja/rozdz-N/audio/{glos-i-klipy,tlo}.wav`, `06-produkcja/muzyka/`.
- Pisze `08-shorty/short_<numer>.mp4` i `.json` (czasy napisów); istniejący plik zostaje jako `.przed-<czas>`.
- `shorty.json` (w folderze filmu `08-shorty/shorty.json`): `shorty.<numer>` = `styl`, `tempo`, `muzyka`, `muz_od`, `seg` [[rozdział, od, do] w sekundach filmu], opcjonalnie `obraz` {"nr kawałka od 0": [[od, do]]} i `fix` {słowo: poprawka}; `style.<nazwa>` = `akcent`, `jasnosc_tla`, opcjonalnie `kolor_tla`, `udzial_koloru`, `linie` (kolory RGB); `start_rozdzialow` (z `06-produkcja/test/film-os.json`); opcjonalnie `poprawki`, `doklej`, `scal`, `obraz_filmu`, `folder_muzyki`, `slowa`.
- `slowa.json`: {"nazwa": [[od, do, "słowo"], …]}, czasy w sekundach filmu (transkrypcja ze znacznikami słów, np. Whisper, robiona osobno; skrypt ich nie robi).
- Short to mała historia z puentą (od–do), nie pojedynczy żart.
- Test 27.11 (roboty): short 1 = 24,22 s i te same napisy co `short_1.mp4`; short 2 = 22,88 s wobec 23,03 s (`short_2.mp4` powstał starszą wersją: ogon 0,9 s zamiast 0,75 s i bez łączenia pojedynczych słów, więc podział napisów też się różni).
