---
title: Proces RoboNews – dodatki do części wspólnej i procesu filmów
type: concept
status: active
version: v1
requires: w34
tags: [proces, film, youtube, roboty, newsy]
related:
  - "[[proces-wideo-wspolny]]"
  - "[[proces-filmow]]"
---

# Proces RoboNews (v1)

> **Wymaga części wspólnej w34: [[proces-wideo-wspolny]]. Przeczytaj ją najpierw** (`procesy/wideo/proces-wideo-wspolny.md`), **potem [[proces-filmow]]**. Tu są tylko dodatki RoboNews i wyjątki z numerem W. Zmiany zapisuj według „Jak zmieniać” w części wspólnej.

## Wyjątki od części wspólnej
Brak. Wyjątki z [[proces-filmow]] obowiązują.

## Czym jest RoboNews
Cotygodniowe newsy o branży robotów, głównie z Chin kontynentalnych i USA. Twój kanał, ok. 10 min, 1 odcinek na tydzień. Sukces to wyświetlenia; próg ustala Boss (np. po 8 odcinkach względem średniej kanału).
- **Własny wkład przy każdym newsie: werdykt użytkownika.** Dlaczego: cudze nagrania pod samym głosem YouTube uznaje za „reused content”, czyli brak monetyzacji i roszczenia.

## Wyjątki od procesu filmów
[[proces-filmow]] obowiązuje cały, poza tym:
- **Zastępuje „Temat” (v70) i research okresami (kroki 1–2, mapa tematu):** newsy z ostatnich 7 dni. Najpierw skrypt skanuje oficjalne kanały firm (`narzedzia/robo-news/kanaly-tydzien.py`, daty z yt-dlp), potem Gemini osobno dla Chin i dla USA, z oryginalnym źródłem i oryginalnym nagraniem przy każdym newsie. Szef sprawdza daty i kluczowe linki, potem wybiera 4–6 newsów i jedną główną historię.
- **Zastępuje temat hooka, tytułu i miniaturek (krok 4, Etap B2 pkt 1–2):** jedna główna historia tygodnia, nigdy „przegląd N newsów”. W hooku zamiast lektorki mówi użytkownik (punkt o głosie). Reszta zasad hooka zostaje. Dlaczego: ryzyko z werdyktu Bossa.
- **Zastępuje scenariusz (krok 4) i listę ujęć (krok 4a):** zamiast tekstu dla lektora lista scen do komentowania i wstępny montaż, jeden klip na scenę. Lista to plik `.json` dla nagrywarki: `tytul`, `slownik`, `sceny` (`id`, `tytul`, `wideo`, `notatka` = 2–3 hasła, bez tekstu do czytania); tryb opisuje karta nagrywarki lektora (v1.2). Obraz nie idzie za scenariuszem (v12): montaż końcowy dopasowuje się do głosu użytkownika.
- **Zastępuje głos (krok 11: lektorka AI, udział gospodarza ok. 20%, rozkład v40) i lektorkę w hooku (krok 4, v75):** mówi tylko użytkownik, bez głosu AI. Nagrywa w nagrywarce lektora (W9), w trybie „wolny komentarz do wideo”: wideo scena po scenie, komentarz swobodny, bez czytania. Wynik `nagrania/komentarz.json` (mowa od–do, słowa z czasami) prowadzi montaż.
- **Zastępuje kolejność kroków (timeline, krok 5):** research → wybór newsów → wstępny montaż scen → nagranie komentarza → montaż pod głos → render hooka (krok 12, STOP użytkownika zostaje) → reszta jak w filmie.

## Do ustalenia
Dzień tygodnia publikacji (godzina: W12), próg sukcesu (Boss), nazwa (dziś robocza).

## Historia zmian
