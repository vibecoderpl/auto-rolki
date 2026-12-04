# Zlecenie (wzór): wrzucenie filmu jako ZAPLANOWANY

Wypełnia szef projektu. Wykonuje agent przeglądarki na koncie kanału użytkownika.

F = `<folder filmu>`, P = `F/07-publikacja`.

Przeglądarka i kanał: `<przeglądarka z zalogowanym kanałem>`, kanał **`<nazwa kanału>`**. Przed czymkolwiek sprawdź w Studio, że kanał się zgadza. Logowanie robi użytkownik: nie wpisuj haseł i nie obchodź CAPTCHA.

- **Plik:** `F/06-produkcja/<plik>.mp4`. Okno wyboru pliku nie przyjmuje ścieżki? Użyj mostu `render/most_wideo.py <plik> <wolny port>`.
- **Tytuł (dosłownie):** z `P/wybor.json` (tytuł wybrany na stronie oceny).
- **Opis:** z `P/paczka.md`, sekcja „Opis YouTube”, w całości, z rozdziałami. **Tagi:** z sekcji „Tagi”.
- **Ustawienia:** język, kategoria, „nie dla dzieci”, „Zmienione/AI treści” zgodnie z prawdą.
- **Widoczność: Zaplanuj, `<data>`, `<godzina>`.** Nie upubliczniaj od razu.
- **Miniaturki, test A/B (3):** wybrane na stronie oceny. Test A/B niedostępny przy wrzucaniu? Ustaw pierwszą miniaturkę i napisz w raporcie, że test trzeba włączyć po publikacji.
- Po wrzuceniu: zapisz wynik sprawdzenia praw autorskich z okna wrzucania.

Raport do szefa (2–4 linijki): link, potwierdzona data i godzina publikacji, czy test A/B działa, prawa autorskie, co nie wyszło.
