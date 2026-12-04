---
title: Proces teledysku (format krótki, pod tekst piosenki)
type: concept
status: active
version: v3.5
requires: w34
tags: [teledysk, proces, youtube, codex, gemini]
related:
  - "[[proces-wideo-wspolny]]"
  - "[[proces-filmow]]"
---

# Proces teledysku (v3.5)

> **Wymaga części wspólnej w34: [[proces-wideo-wspolny]]. Przeczytaj ją najpierw** (`procesy/wideo/proces-wideo-wspolny.md`). Tu są tylko dodatki teledysku i wyjątki z numerem W. Zmiany zapisuj według „Jak zmieniać” w części wspólnej.

## Wyjątki od części wspólnej
- **Zastępuje W11 (muzyka cięta pod obraz):** utwór jest stały, więc obraz tnie się pod utwór (W6, mapa audio). Reszta W11 obowiązuje.

Format krótki, osobny proces.

## Kroki
1. **Scenariuszem jest tekst piosenki.** Bez lektora i researchu. Najpierw tekst z czasem słów (Whisper na wokalu, poprawka Gemini, onsety z energii wokalu) i mapa audio: bity, dropy basu, początki zdań.
2. **Styl wybiera użytkownik** z kilku naprawdę różnych propozycji Codexa, po jednym kadrze z tej samej sceny. Najpierw Gemini (`agy`) słucha całej piosenki i podaje brzmienie, przebieg emocji, najmocniejsze momenty i style pasujące do dźwięku. Styl dobieramy do brzmienia, nie tylko do tekstu. Okładką albumu się nie sugerujemy.
3. **Plan scen:** jedna scena na zdanie, trwa całe zdanie, min. ok. 3 s, obrazy się nie powtarzają. Każda scena ma poziom: **A** pełne 3D ok. 30% (szczyty emocji, bez oszczędzania), **B** średnie 3D ok. 30% (warstwy z paralaksą + ruch postaci), **C** 2D z animacją udającą 3D ok. 40%. Poziom przydziela agent z tekstu i emocji, zatwierdza użytkownik.
4. **Grafiki:** Codex (kilka workerów, limit: patrz W5). Prompty, ramki bohatera i kontrola klatek: modele według W2. Ruch postaci to klatki póz z Codexa.
5. **Reguły domyślne silnika:** wejście sceny ≤0.25 s i obraz widoczny od początku zdania; wyjście ≤0.2 s; zoom nie ucina głowy i nie jest ciągły; w każdej scenie jest ruch; słowa na ekranie ±0.1 s od onsetu lektora; każde uderzenie basu widać na ekranie; przejścia dobierane parami scen; bohater nie teleportuje się na cięciu (pozycja w prompcie, alarm przy skoku >25%).
6. **Kontrola po renderze:** patrz W7. W teledysku: sceny A ogląda agent w całości, B i C wyrywkowo.
7. **Oś czasu w edytorze `narzedzia/wideo/timeline-scen`.** Użytkownik tnie, przesuwa i zamienia sceny i od razu widzi wynik. Skrócona scena przyspiesza, uderzenia zostają na bitach muzyki, a zmienione sceny renderują się same w tle. Uwaga dostaje czas kliknięcia; agent ją wprowadza i usuwa.
8. **Plakietki** na początku i końcu: Twój kanał „teledysk” (stałe), a pod autorem piosenki jego nazwa i „piosenka”. Podpis autora zależy od twórcy utworu.
9. **Publikacja** tylko za zgodą autora piosenki (DistroKid, Content ID) i po „tak” użytkownika. Autor piosenki jako współtwórca na YouTube.
10. **Krok końcowy:** przegląd procesu i wpis historii, patrz W10.

## Dlaczego
- Użytkownik ręcznie poprawił ok. 65 scen i powtarzał te same wzorce: wejścia za długie (ok. 28 scen), brak ruchu postaci (ok. 16), słowa nie zgrywają się z lektorem (intro), zoom ucina głowę, powtórki obrazów, niespójne przejścia. Proces ma te błędy łapać sam.
- Whisper spóźnia się o 0.15–0.5 s względem energii wokalu, więc czasy słów bierzemy z energii. Słowo ma być uformowane ok. 0.3 s przed onsetem.
- Użytkownik chce iść w stronę 3D: ponad połowa scen w 3D, a sceny najbardziej emocjonalne widowiskowe.

## Historia zmian
