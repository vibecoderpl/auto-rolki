# Timeline scen

Edytor scenariusza klipu muzycznego (oś czasu, fala, bloki scen). Uniwersalny: wszystko z pliku `sceny.json`.

Wersja v1.0. W procesie: `procesy/wideo/proces-teledyskow.md` krok 7.

Uruchomienie:

    python -I serwer.py <sciezka\do\sceny.json> [port=8910]

Potem otwórz http://127.0.0.1:8910/ (serwer słucha tylko lokalnie). Skróty: przycisk `?` w aplikacji.

- Zapis: autozapis po 1,5 s i Ctrl+S, kopia poprzedniej wersji w `sceny.<data-godzina>.bak.json` (30 najnowszych).
- Plik zmieniony poza edytorem (np. agent wypełnił dziury): bez Twoich niezapisanych zmian edytor sam go wczyta; z nimi pokaże „Wczytaj z dysku / Nadpisz moją wersją”. Nic nie nadpisuje się po cichu.
- Podgląd na żywo: klatki z `proxy.mp4` według pola `zr` sceny (zakres w proxy).
- Scena przelicza się pod swoje miejsce: źródło `src` (czas silnika, okno kamery `oa`–`ob`) rozciąga się na całą scenę, więc skrócona przyspiesza, a wydłużona zwalnia. Bity, dropy i zdania silnik przelicza na czas sceny, więc uderzenia wypadają na muzyce w nowym miejscu. Podział dzieli źródło proporcjonalnie.
- Podgląd na żywo pokazuje to samo tempo (proxy gra szybciej albo wolniej). Sceny, których proxy dokładnie nie pokaże (zmienione tutaj, nowa treść, dziury), renderują się same w tle 2,5 s po ostatniej zmianie, zaczynając od tych najbliżej głowicy. Gotowy render zastępuje proxy (zielona kreska pod blokiem, pomarańczowa kropka = czeka). Lista renderów: `podglady.json` w folderze wyjścia (60 najnowszych).
- `src` przenosi się przy cięciu, zamianie i wklejaniu tak jak `zr`, ale nie zeruje się przy nowym proxy. Zmiana obrazu, presetu albo fokusu liczy scenę od nowa w jej miejscu.
- Uwaga sceny: kliknij moment na osi, potem w pole Uwaga. Czas („0:23.4 – ”) dopisze się sam, a jeśli nic nie wpiszesz, zniknie. `notatki.md` zbiera notatki z osi i uwagi do scen z czasami.
- Podgląd fragmentu: polecenie z pola `podglad` w sceny.json, uruchamiane w `korzen`. Wstawki: `{t0}` `{t1}`, `{plik}` = pełna ścieżka pliku wyjściowego, `{nazwa}` = sama nazwa, `{json}` = plik scen. Silnik dostaje też zmienną `SCENY_JSON`. Nieudany albo przerwany render jest kasowany.
- Miniatury scen specjalnych (bez obrazu) to klatki z proxy (`/klatka`).
- Test logiki edycji: `node test-logika.js` (m.in. 4000 losowych operacji: render zawsze równy podglądowi).
- Cache fali i miniatur: folder `cache\` (można usunąć).
