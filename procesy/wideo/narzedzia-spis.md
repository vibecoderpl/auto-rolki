---
title: Spis narzędzi wideo (karty z wersjami)
type: entity
---

## Spis (szczegóły w `narzedzia/wideo/README.md`)
- **Ustawienia filmu**: wspólny odczyt `film.json`, v1.0.
- **research/**: research tematu z Gemini (`agy`), rozwijanie linków, sprawdzanie.
- **materialy/**: pobieranie zdjęć i klipów (Wikimedia, YouTube, yt-dlp), pomiary, wybór kandydatów.
- **materialy/biblioteka.py**: wspólna biblioteka źródeł z indeksem, v2 – karta niżej.
- **timeline/**: timeline do oceny scen przed renderem.
- **render/**: silnik filmu (warstwy 2.5D, render scenami na GPU, sklejanie), `kontrola-tempa.py`, `arkusz-mp4.py` (arkusze klatek z gotowego pliku).
- **glos/**: obróbka głosu lektora i gospodarza.
- **nagrywarka-lektor/**: nagrywanie kwestii gospodarza i wolny komentarz do wideo, v1.2.
- **plansza/**: plansze kanału (start po hooku, środek pod prośbą o komentarz, koniec) z dźwiękiem.
- **podglad-youtube/**: rozszerzenie do Brave, v3.3.
- **obrazy/**: równoległe generowanie grafik w Codexie.
- **agy-run.sh**: Gemini przez Antigravity CLI; **proces-lint.py**: kontrola plików procesów (hook).
- Strona oceny paczki publikacji (serwer + miniaturki): w folderze filmu `07-publikacja/`.
- **`timeline-scen/`**: edytor osi czasu teledysku (tnij, przesuń, podgląd na żywo, uwagi z czasem), v1.0.

## Karta: biblioteka materiałów

| Wersja | Opis |
| --- | --- |
| 1 | `narzedzia/wideo/materialy/biblioteka.py`: biblioteka `biblioteka-materialow/` (podfolder na film) z indeksem `indeks.jsonl` (id, url, autor, tytul, platforma, pliki, momenty, filmy). `url <adres>` przed pobraniem, `szukaj <fraza>`, `dodaj <plik.jsonl>` po publikacji, `stan`. |
| 2 | Skrypty pobierające (zdjęcia, klipy, podglądy 360p) same sprawdzają bibliotekę przed pobraniem i logują „z biblioteki”; biorą tylko całe nagrania w wystarczającej jakości, brak pliku na dysku = zwykłe pobranie. |

Zasada w procesie: W9 części wspólnej (w17).

## GitHub
Uwaga techniczna: token w środowisku nie tworzy repozytoriów; repozytorium zakłada użytkownik.
