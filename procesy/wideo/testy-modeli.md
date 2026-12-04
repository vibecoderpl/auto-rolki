---
title: Testy modeli i narzędzi w procesie wideo
type: decision
status: active
---
# Testy modeli i narzędzi w procesie wideo

Cel: obniżyć koszt i zostać przy najnowszych modelach. Wszystkie modele z effort medium. Ocena użytkownika na ślepo (litery zamiast nazw). Krótki test, jeden fragment: do powtórzenia kiedyś.

| Test | Zadanie | Wynik |
|---|---|---|
| Scenariusz | ten sam fragment (ok. 280 słów, ta sama paczka researchu) | 1. Claude Sonnet 5.5 i Gemini 4 Hydrogen (ex aequo, bardzo dobre) · 2. Claude Opus 5.5 (minimalnie słabszy) · 3. GPT-6.2 Sol · 4. Gemini 4 Neon (zdecydowanie najsłabszy) |
| Szef | uwagi do szkicu scenariusza v1 | Claude Opus 5.5 zdecydowanie lepszy od Sonneta 5.5: skupia się na emocjach i ludziach, więc widz obejrzy chętniej |
| Research | jeden okres, linki sprawdzone skryptem | Hydrogen medium: 36 pozycji, 32 OK, 1 martwy link; Sol: 46, 34 OK, 1 martwy; Neon: 51, 36 OK, 10 martwych. Hydrogen wystarcza jako domyślny |

Decyzje użytkownika: szef Opus 5.5 effort medium, jeden na cały film. Szkic scenariusza: Hydrogen medium albo Sonnet 5.5 z puli Antigravity (osobny limit); szef wybiera według zrzutów limitów ze startu. Domyślnie najtańsze nowe modele (Hydrogen medium, Codex Sol), Neon tylko przy problemach; recenzję scenariusza robi szef (Neon napisał najsłabszy scenariusz, a uwagi Opusa wygrały). Argon wypada (znika, zastąpi go Gemini 4 Carbon).

**Pula Claude w Antigravity:** `agy-run.sh <folder> claude-sonnet-5-5-medium` działa bez okna (log: model „Claude Sonnet 5.5 (Medium)”), ten sam scenariusz testowy w ok. 1 min, poziom podobny do zwycięzcy B. Osobny limit, nie zużywa limitu Claude Code.

**Starsze testy (poprzedni film, przeniesione z procesu filmów v64):**
- Neon medium: wszystkie linki żywe, najdokładniejsze dane, ale same klasyki; w poleceniu „pomiń najbardziej znane, szukaj mniej oczywistych”.
- Argon: najmniej oczywiste znaleziska, ale 24 z 46 linków martwych (zgadywane adresy); szybki limit tygodniowy. Wypada.
- Hydrogen High: jakość podobna do Neona, więcej zdjęć (12 vs 7), 2 martwe linki na 50, 2× wolniej; uzupełnia Neona (wspólne linki tylko 3).
- 3.8 Flash: za wolny (8 min na zadanie).
- Momenty z transkryptów: Neon, 303 cytaty potwierdzone dosłownie, ok. 5 min na okres.

Na później: test Codex `gpt-6-luna` kontra Sol na pracy mechanicznej.

## NVIDIA Build
Darmowy endpoint na razie nie do pracy nad filmami („ta Nvidia jest nie do używania, bo za długo się czeka”); do ponowienia w innych godzinach (mniejsze obciążenie), z limitem 5 min na model.
- Test: przeróbka fragmentu przykładowego scenariusza (ok. 925 słów, cel 450). Z 8 modeli tekst oddały 2 (Nemotron 3.5 Super, GLM 5.3 Flash), obie wersje zignorowały limit słów (660–711).
- Mistral Large 4: 2–4 tokeny/s. Kimi K3.1 Pro nie odpowiedział w 90 s. Błędy 504 to w większości strona NVIDII.
- Otwarte: Mistral i Kimi nie dostały uczciwej próby na pełnym zadaniu (dwa zadania padły z naszej winy). Wersji B i G użytkownik nie ocenił. Przy ponowieniu: streaming, limit 5 min, każdy model osobno.

## Colab, Mistral i BiRefNet
Test na Colab L4 (AI Pro) — wnioski do ewentualnego wykorzystania w procesie tworzenia filmu.
- **Tekst: nie przez Colab.** Mistral Small na L4: 3,5 min, błąd językowy, zmieniony fakt, 700 słów zamiast 450. Medium 3.5 wymaga G4/H100 i ładowania 15–30 min. Użytkownik uznał, że Mistral Medium 3.5 (Le Chat) pisze lepiej, więc jeśli do procesu, to przez API (ok. 1–4 $ na film). Decyzja o wydatku: użytkownik.
- **Obrazy: tak, w teorii, do testu.** Depth Anything V2 Large: 14 s na zdjęcie. Kandydaci do kroku 9 (2.5D): lepsza głębia, wycinanie osób (SAM/BiRefNet) zamiast rembg, powiększanie słabych zdjęć archiwalnych.
- **BiRefNet:** na 2 zdjęciach osoby ze sceny wyciął ją równie dobrze jak rembg (raz dorzucił kawałek tła). Nierozstrzygnięte: zdjęcie, na którym rembg się mylił, nie jest zapisane. Przed zmianą kroku 9 test na zdjęciach z tłumem.
- Bez zmian: lektorka Gemini TTS, Whisper, render AMD.
- Nieoficjalne CLI do Flow / Flow Music grożą banem konta Google; oficjalnie Lyria przez Gemini API (ok. 0,08 $ za piosenkę).
