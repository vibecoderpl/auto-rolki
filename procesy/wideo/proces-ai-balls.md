---
title: Proces AI-balls – dodatki do części wspólnej i procesu shortów
type: concept
status: active
version: v4.2
requires: w34
tags: [proces, shorty, tiktok, ai-balls, blender]
related:
  - "[[proces-wideo-wspolny]]"
  - "[[proces-shortow]]"
---

# Proces AI-balls (v4.2)

> **Wymaga części wspólnej w34: [[proces-wideo-wspolny]]. Przeczytaj ją najpierw** (`procesy/wideo/proces-wideo-wspolny.md`), **potem [[proces-shortow]]**. Tu są tylko dodatki AI-balls i wyjątki z numerem W. Zmiany zapisuj według „Jak zmieniać” w części wspólnej.

## Wyjątki od części wspólnej
- **Zastępuje W11 (ElevenLabs tylko awaryjnie):** głosy kul zawsze z ElevenLabs (krok 4). Muzyka i efekty bez zmian.
- **Zastępuje W11 (dźwięk razem z timeline'em):** AI-balls nie ma timeline'u, więc dźwięk użytkownik ocenia na renderze testowym (krok 6).
- **Zastępuje W7 (`RENDER PODSUMOWANIE`, `FILM_GPU`):** renderuje Blender EEVEE, który liczy tylko na karcie i tej linii nie pisze. GPU sprawdzamy w pierwszych klatkach: obciążenie karty i czas klatki w logu Blendera (ok. 3,5–4 s; dużo dłużej = błąd).

## Czym jest AI-balls
Satyra: modele AI jako kule 3D w stylu countryballs (Pixar) oceniają „Polska kontra inny kraj albo kultura”. Animacja w Blenderze ze skryptu, bez generacji AI na odcinek. Dlaczego: generacja na każdą scenę jest droga, a postać wychodzi za każdym razem inna („focus on 3D, it has potential”). Start: samodzielne shorty i TikToki, żeby sprawdzić zasięg.

Brief kroku wskazuje trzy pliki: część wspólną, [[proces-shortow]] i ten (patrz W3).

## Wyjątki od procesu shortów
[[proces-shortow]] obowiązuje cały, poza tym:
- **Zastępuje „mała historia od–do” (v1.9):** jedno pytanie, pięć odpowiedzi (cztery kule i tabliczka Basala) i puenta: reakcja jednej kuli (struktura niżej).
- **Zastępuje lektorkę („Tempo”):** mówią kule, każda swoim głosem. Tempo głosów ustala pierwszy short, potem jest stałe (`glosy.json`).
- **Zastępuje napisy po 3–6 słów („Tempo”):** kwestia w dymku nad mówiącą kulą (`nakladki.py`), słowo po słowie z głosem (krok 8); GPT może mieć ścianę tekstu (gag).
- **Zastępuje minimum ujęcia („Tempo”), tylko ostatnie ujęcie (v4):** powrót do pętli po puencie trwa min. 0,8 s, żeby koniec był ok. 1 s po puencie.
- **Nie dotyczy:** „Dwa style na film” i „Podobny film” (short samodzielny, bez filmu głównego).

## Struktura shorta (seria „1 pytanie, 5 AI”, ok. 24 s)
Pytanie (0–2 s) → GPT → Claude → Gemini → Kimi (krótko) → wszyscy patrzą na Basala, tabliczka → puenta → pętla (ostatnie słowo przechodzi w pytanie od nowa). Bez intro, konflikt od 1. sekundy, bez dźwięku nie publikujemy (research: `ai-balls/research/wynik-viral.md`).
- **Puenta (v2):** ostatnie ujęcie to reakcja jednej kuli na głos, 2–5 słów (nigdy Basal). Kulę wybieramy pod najzabawniejszy kontrast z odpowiedzią Basala, np. Kimi sucho „Basal ma rację.”, GPT „Świetna odpowiedź!” po NIE, Claude „Przepraszam za niego.”. Zasada końca shortów zostaje, to nie wyjątek: po głosie muzyka do pełnej, patrz „Treść i dźwięk” w [[proces-shortow]].

## Treść
- **Prawdziwe odpowiedzi modeli**, skrócone do najśmieszniejszych fragmentów: charakter przerysowany, rdzeń prawdziwy. Pełne odpowiedzi zostają jako dowód.
- Odpowiedzi nie są zabawne → inne pytanie. Żartów modelom nie dopisujemy, bo ustawiony wynik widz wyczuje. Jedyna nasza kwestia to puenta, w scenariuszu oznaczona „reakcja” (nie z czatu).
- Satyra bez polityki, złośliwych stereotypów i zgranych klisz (pierogi, wódka). Działa autoironia (PKP, Żabka).

## Postacie
| Kula | Charakter |
|---|---|
| GPT | lizus, emotki, pewny siebie i w błędzie; ściana tekstu |
| Claude | przeprasza, zastrzeżenia |
| Gemini | liczy źródła i dane |
| Kimi | krótko, rzeczowo |
| Basal | zły; **nigdy nie mówi**, tylko tabliczki TAK (lewa od widza) i NIE (prawa) |

- **Głosy (v2):** jeden gotowy głos ElevenLabs na kulę: premade albo z Voice Library bez dopłaty (mnożnika). Nigdy klonowanie ani tworzenie głosów (Voice Design, Instant i Professional Voice Clone) („Don't do the cloning or creating our own voices”). Pierwszy short dobiera je do charakterów i zapisuje (z id głosu) w `ai-balls/glosy.json`; potem są stałe.
- **Tabliczki Basala (v4):** w spoczynku tyłem do widza; tył to karton z dużym „?” (`tabliczka()` w `kulki.py`). Przy wyborze podnosi jedną, obraca napisem do widza, potem odkłada tyłem. Napisu nie widać wcześniej, także gdy Basal się odwraca (`tabliczka()` w `film.py`). Obrót ma swój dźwięk. Dlaczego karton: biały pusty tył w zbliżeniach wyglądał na błąd.
- **Odpowiedź Basala** to prawdziwe TAK albo NIE polskiego modelu Basal, z jego czatu (krok 2).
- **Napis Basala na ekranie (v4):** samo TAK albo NIE, bez pewności i procentów („the text should be yes or no. Just it”).

## Kroki
Folder shorta: `ai-balls/shorty/<NN>-<slug>/` (dalej „folder”). Nazwa scenariusza w kodzie: `s<NN>` (np. `s01`). Kto: wiersz tabeli W2.

0. **Start.** Pytanie o limity i zaległe zadania (W2, W10). Folder ze `STAN.md` (W1). Kto: szef.
1. **Pytanie.** Polska kontra inny kraj albo kultura, z odpowiedzią tak/nie (dla Basala), zgodne z „Treścią”. Podaje je użytkownik albo szef wybiera z ok. 5 kandydatów (kandydaci: szkic scenariusza, W2). Wynik: `STAN.md`.
2. **Prawdziwe odpowiedzi.** Agent zalogowanej przeglądarki (W2, stały) w Brave użytkownika (Claude in Chrome): to samo pytanie, słowo w słowo, w darmowym czacie GPT, Claude, Gemini i Kimi oraz w czacie modelu Basal, każde w nowej rozmowie, w jednym przebiegu. Basal dostaje to samo pytanie z prośbą o samo TAK albo NIE. Wynik: `odpowiedzi/<model>.md` (pełny tekst, data, model, link do rozmowy). Kontrola: niezabawne → krok 1.
3. **Scenariusz ok. 24 s** według struktury. Szkic: szkic scenariusza (W2), recenzja szefa. Wynik: `scenariusz.md` (kula, kwestia, źródło w `odpowiedzi/` albo „reakcja” przy puencie, tabliczka, liczba znaków). Kontrola: szef porównuje każdą kwestię poza puentą z pełną odpowiedzią.
4. **Głosy, czasy, plan dźwięku.**
   - **Generacja (v3):** `narzedzia/wideo/elevenlabs-glosy.py <folder>` najpierw wypisuje kwestie, znaki, kredyty (Flash v2.5: 0,5 kredytu na znak) i konto, nic nie generuje; `--tak` generuje brakujące pliki. Wejście: `glosy.json` w folderze (konto, id głosów, kwestie).
   - **Zgoda tylko na dodatkowe pieniądze (v3, patrz W1):** generacja i poprawki w ramach kredytów, które już są na koncie, bez pytania. Pytamy, gdy krok kosztuje dodatkowo: zakup albo zmiana planu, dokupienie kredytów, przekroczenie limitu.
   - ElevenLabs Flash v2.5 (tej roli nie ma w W2; wybór użytkownika), głosy z `glosy.json`, jedna kwestia = jeden plik w `glosy/`.
   - **Klucze i konta (v3):** zmienne środowiskowe (np. `ELEVENLABS_API_KEY` lub `ELEVENLABS_API_KEY_<KONTO>` dla wielu kont). Wszystkie konta są na planie free, bez licencji komercyjnej (publikacja: krok 10). Szef wybiera konto z wystarczającą liczbą kredytów i zapisuje je w `STAN.md` i w polu `konto` w `glosy.json`. Wartości kluczy nigdy nie wypisujemy (log, raport, czat).
   - **Czasy i kontrola głosów (v3):** `narzedzia/wideo/glosy-czasy.py <folder>`: transkrypt (faster-whisper) porównany z tekstem, długość, początek i koniec mowy, obwiednia głośności co 1/30 s, czasy słów (`slowa`, v4) → `czasy.json` (patrz W4).
   - Plan dźwięku przed animacją (W11): muzyka ze wspólnego folderu, efekt każdej kuli, obrót tabliczki, puenta i muzyka po niej, każde z czasem → `plan-dzwieku.json`.
5. **Animacja.** Funkcja `s<NN>()` w `film.py` (i wpis w słowniku scenariuszy na dole) oraz `scen_s<NN>()` w `nakladki.py` (wpis w `SCEN`), czasy z `czasy.json`, mocne uderzenia widać (W6). Kto: kod (W2, wymienny). Kontrola na klatkach testowych: twarze duże, ruchy wyraźne, w pionie kamera blisko, tekst w dymku czytelny (uwagi użytkownika).
   - **Ujęcia (v4):** każde przez `ujecie(t0, t1, start, koniec, lens)` w `film.py`: jeden ruch kamery od `t0` do `t1`, twarde cięcie w `t1`. Długości i zakazy: patrz „Tempo” w [[proces-shortow]]. Dlaczego: w poprzednim shorcie kamera przejeżdżała między kulami w 5–7 klatek (dymki jechały razem z nią), przebitki trwały 1,0–1,2 s, a Gemini miał cięcie na tę samą kulę.
   - **Kamera z ukosa, bez ujęć reakcji (v4.1):** mówiący w ujęciu `ukos(k, strona, d=7.5, kat=40, prz=0.55)`, obiektyw 50 mm: kamera po skosie do rzędu, mówiący blisko, sąsiedzi za nim wzdłuż stołu, sąsiad od strony kamery poza kadrem. Reakcje widać w tle, więc mówiący jest zawsze w kadrze. Basal nigdy od strony kamery (tabliczki wystają): GPT tylko z lewej, Claude tylko z prawej, ich drugie ujęcie to zbliżenie z przodu (`cu()`). Plan ogólny: wzdłuż stołu od lewego końca, cała piątka w pionowym kadrze. Dlaczego: dymek przypięty przy krawędzi w przebitkach reakcji wyglądał na błąd („maybe we could look from different camera direction so we dont have to think of workarounds?”).
6. **Render testowy dla użytkownika** (hook z W1): cały short, bo trwa 24 s, w niższej jakości (`PROBKI=8`), z nakładkami i dźwiękiem. Uwagi → `STAN.md` i poprawki.
   - **Kontrola ujęć (v4):** przed każdym renderem całości (krok 6 i 7) `film.py` sam uruchamia `narzedzia/wideo/kontrola-ujec.py` na `pozycje.json`: przejazd zamiast cięcia, za krótkie ujęcie, cięcie na prawie ten sam kadr = błąd i render stoi. Przy `pozycje` i `klatki=` nie działa, wtedy uruchom ją ręcznie (Polecenia).
7. **Pełny render** (`PROBKI=24`, jeden Blender naraz): ok. 3,5–4 s na klatkę, 24 s ≈ 45 min. Najpierw klatki podglądu przenieś z `filmy/s<NN>/klatki/` do `filmy/s<NN>/podglad/`: `nakladki.py` bierze każdy PNG z `klatki/`, więc stare klatki z dłuższej wersji wejdą na koniec filmu. Kontrola: kontrola ujęć (krok 6), GPU (wyjątek od W7), monitor logu (W7).
8. **Nakładki i dźwięk:** `nakladki.py` (obraz bez dźwięku), potem miks według planu (W11). Wynik: gotowy MP4 w folderze.
   - **Dymek zgodny z mową (v4):** słowo pojawia się, gdy pada w nagraniu. Kwestię mówioną dodaje `mow(gid, kto, koniec, od)` w `scen_s<NN>()`: czasy słów ze `slowa` w `czasy.json` plus start głosu z `plan-dzwieku.json`; `od` = cięcie na mówiącego, dymek nie wchodzi wcześniej. Pisanie stałym tempem (45 znaków/s) tylko dla tekstu, którego nikt nie mówi (gag, np. lista Gemini).
   - **Mówiący poza kadrem (v4, od v4.1 tylko zapas):** mówiący jest zawsze w kadrze (krok 5); gdyby wyszedł, jego dymek (kwestia mówiona) zostaje przy krawędzi kadru od jego strony.
   - **Pytanie tylko na karcie startowej (v4),** bez stałego nagłówka przez cały short.
   - **Kontrola nakładek (v4):** `nakladki.py` sam sprawdza cięcia (`sprawdz_ciecia()`): nakładka widoczna w ujęciu krócej niż 0,3 s (mignięcie przy cięciu) zatrzymuje składanie.
   - Dlaczego: w poprzednim shorcie tekst w dymku wyprzedzał głos, pytanie wisiało na ekranie cały film, a dymki migały 2–3 klatki na poprzednim ujęciu.
9. **Kontrola:** „Kontrola przed oddaniem” z [[proces-shortow]] i W7. Do tego: Basal bez głosu, napis tabliczki niewidoczny przed obrotem (klatki wokół każdego wyboru), pętla płynna, każde zdarzenie z planu ma dźwięk (W11), dymki nie wyprzedzają głosu. Kto: skrypty, kontrola klatek i odsłuch (W2), szef.
   - **Skrypty pilnują (v4, patrz W1):** kontrola ujęć (krok 6) i kontrola nakładek (krok 8) same zatrzymują render i składanie. Te zasady były już w [[proces-shortow]], a render testowy poprzedniego shorta je złamał („you're making the standard mistakes which we solve in the short format process”).
10. **„Tak” i publikacja:** przed „tak” **licencja głosów (v3):** konta free jej nie dają, więc użytkownik decyduje o płatnym planie (pieniądze, W1). Potem głosy generujemy ponownie na płatnym koncie, a nowe audio ma inne długości: znowu `glosy-czasy.py` i sprawdzenie czasów animacji. Dalej jedno „tak” (W1), termin i platformy (W12), ustawienia z „Publikacji” w [[proces-shortow]]. **Rytm (v4.2): jeden short AI-balls dziennie**, w jego slocie z siatki W12 (13:00). W opisie autorzy modeli Sketchfab użytych w shorcie, z linkiem i licencją CC BY (`test-3d/assets/LICENCJA.txt`), np. „Glove by LucineStudio (Sketchfab)”. Potem W10.

## Polecenia
```bash
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; cd ai-balls/test-3d
"$B" -b -P film.py -- s01 pozycje                             # tylko pozycje.json, bez renderu
python ../../narzedzia/wideo/kontrola-ujec.py filmy/s01/pozycje.json  # kontrola ujęć bez renderu (krok 6)
"$B" -b -P film.py -- s01 klatki=30,300,600                   # klatki testowe -> filmy/kontrola/s01-<klatka>.png
PROBKI=8  "$B" -b -P film.py -- s01 > filmy/log-s01.txt 2>&1  # krok 6
PROBKI=24 "$B" -b -P film.py -- s01 > filmy/log-s01.txt 2>&1  # krok 7 -> filmy/s01/klatki/
PODGLAD=5,12,19 python nakladki.py s01                         # PNG z nakładką w tych sekundach
python nakladki.py s01                                         # filmy/s01.mp4 (h264_amf, bez dźwięku; najpierw kontrola nakładek)
```
`render_wszystko.sh` renderuje tylko 3 filmy testowe i kasuje ich klatki: dla shorta go nie używamy.

## Kod i braki
- `ai-balls/test-3d/` (Blender 5.3): `kulki.py` postacie (`POSTACIE`; nowa kula = wpis + `logo-<model>-rgba.png`), `rekawica.py` dłonie, `lokacje.py` scenografie (Sketchfab CC BY, autorzy w `assets/LICENCJA.txt`), `film.py` scenariusze, `ujecie()`, `ukos()` i `pozycje.json` (z kamerą `_kam`), `nakladki.py` dymki, napisy, kontrola nakładek i MP4.
- `narzedzia/wideo/` (v4): `elevenlabs-glosy.py` głosy, `glosy-czasy.py` czasy, czasy słów i kontrola głosów → `czasy.json` (krok 4), `kontrola-ujec.py` kontrola ujęć (krok 6).
- Tekst zawsze nakładką: zmiana tekstu bez nowego renderu.
- **Brakuje** (buduje pierwszy short i od razu dokłada do zestawu, W9). Ogólne skrypty (miks) idą do `narzedzia/wideo/` z kartą, części Blendera zostają w `test-3d/`:
  1. `czasy.json` → klatki w `film.py` (dziś wpisane ręcznie; dymki w `nakladki.py` biorą już czasy słów, v4);
  2. `mowi()` z obwiedni głośności (`glosnosc` w `czasy.json`; dziś stały rytm);
  3. miks głosów, muzyki i efektów do MP4 z `nakladki.py` (dziś bez dźwięku, więc blokuje krok 6); start: `narzedzia/wideo/render/miks_sciezki.py`;
  4. karty `elevenlabs-glosy.py` i `glosy-czasy.py` w `narzedzia/wideo/README.md` (W9).

## Historia zmian
