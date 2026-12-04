# Podgląd na YouTube

**Jedna wspólna kopia dla wszystkich filmów: `narzedzia/wideo/podglad-youtube`** (ten folder). Wczytuj ją z tego folderu. Od 3.7 rozszerzenie przeładowuje się samo, gdy zmieni się `version` w `manifest.json` (przy następnym wejściu na YouTube lub otwarciu okienka), i odświeża karty YouTube poza `/watch`. Każda zmiana plików = podbicie `version`. Starsze wersje (≤3.6) wymagają jednego ↻ przy rozszerzeniu w `brave://extensions`. Test: `python -X utf8 test_samoprzeladowanie.py`.

1. W Brave otwórz `brave://extensions`, włącz **Tryb dewelopera** i kliknij **Załaduj rozpakowane**. Wskaż folder zawierający ten plik. Jeśli stara kopia rozszerzenia jest włączona, wyłącz ją.
2. Uruchom serwer oceny filmu i na stronie oceny kliknij **Otwórz na YouTube**: port ustawia się sam (v3.5). Ręcznie nadal można: ikona rozszerzenia, port, **Zapisz** (domyślnie `8798`).
3. Otwórz stronę główną YouTube lub odśwież kartę. W domyślnym trybie **Wszystkie** przewijaj feed, aby zobaczyć każdą zaznaczoną miniaturkę w osobnym kafelku. W okienku są też tryby **Porównaj** i **Szukaj**.

Na stronie oceny zaznacz dowolną liczbę miniaturek i kliknij **Otwórz na YouTube**.
W **Porównaj** zobaczysz do trzech kafelków naraz, w **Szukaj** jeden.
W **Wszystkie** i **Porównaj** odświeżenie strony głównej YouTube losuje kolejność i miejsca miniaturek, a przewijanie zachowuje ułożone kafelki.
Zmień **Główną** w okienku rozszerzenia lub na stronie oceny. Serwer Jobsa zapisuje ją w `wybor.json`.
Klikaj **Następna** w okienku rozszerzenia, aby przejść przez wszystkie wybrane warianty.
Najedź na miniaturkę na YouTube i kliknij **✕ Odznacz**. W przyciemnionym kafelku kliknij **Cofnij**, aby przywrócić wybór.
**Następna** pomija odznaczone. Strona oceny odświeża wybór po powrocie na kartę, jeśli serwer obsługuje zapis z rozszerzenia.
Wróć na stronę oceny, zostaw trzy miniaturki do testu A/B i kliknij **Zapisz wybór**.

Strona oceny nowego filmu (wzór: `wzor-paczki/ocena.html`) otwiera `"https://www.youtube.com/#pv-port=" + location.port`. Rozszerzenie (`port.js`) zapisuje ten port i czyści adres.

Serwer powinien nasłuchiwać na `127.0.0.1` i udostępniać:

- `GET /wybory` z JSON-em zawierającym `wlasny` lub `tytul` (pierwszeństwo ma niepusty `wlasny`) i `miniatury` (lista różnych identyfikatorów złożonych z litery `A`–`Z` i najwyżej dwóch cyfr, np. `K8`, `K11`). Pusta lista pozwala wyświetlić sam tytuł w okienku.
- `GET /miniatura_<identyfikator>.jpg` dla każdej wybranej miniaturki, np. `/miniatura_A.jpg` lub `/miniatura_T1.jpg`.

Jeśli serwer filtruje nagłówek `Origin`, powinien dopuszczać odczyt tych ścieżek z `chrome-extension://…`.
