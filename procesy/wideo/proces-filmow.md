---
title: Proces filmów (dokument historyczny, anime) – dodatki do części wspólnej
type: concept
status: active
version: v98
requires: w34
tags: [proces, film, youtube, historia, anime]
related:
  - "[[proces-wideo-wspolny]]"
  - "[[proces-teledyskow]]"
---

# Proces filmów (v98)

> **Wymaga części wspólnej w34: [[proces-wideo-wspolny]]. Przeczytaj ją najpierw** (`procesy/wideo/proces-wideo-wspolny.md`). Tu są tylko dodatki filmu i wyjątki z numerem W. Zmiany zapisuj według „Jak zmieniać” w części wspólnej.

## Wyjątki od części wspólnej
- **Zastępuje W11 (użytkownik ocenia dźwięk razem z timeline'em):** timeline filmu idzie bez użytkownika (krok 5), więc plan dźwięku sprawdza szef, a użytkownik ocenia dźwięk na renderze hooka (krok 12, v75).
- **Zastępuje W9 (sprzątanie kasuje tylko pliki robocze):** kasujemy też gotowy film i jego shorty, gdy są już na YouTube; źródeł dalej nie kasujemy (Etap C, v78).

## Czym jest film
Anime o prawdziwym zdarzeniu albo historia z prawdziwych zdjęć. Od pomysłu do publikacji na YouTube. Historia zmian: na końcu pliku.
**Długość (v68, v70):** wybieramy na film, domyślnie 10–20 min; sprawdzamy, która działa. Proces jest jeden dla każdej długości: hook (75–90 s) i udział gospodarza (ok. 20%) są stałe, a liczba rozdziałów (ok. 3–5 min na rozdział) i zakres researchu zależą od długości i tematu. Dlaczego: film kosztuje dużo czasu i pieniędzy, więc nie robimy go codziennie.
**Temat (v70):** zwykle jedna konkretna historia (wydarzenie albo okres), a do niej to z życia bohatera i jego firmy, co ma dla niej znaczenie albo zaciekawi widza (zabawne, zaskakujące). Całe życie tylko wtedy, gdy temat tego wymaga („we are talking mostly about the topic, but we are adding some more information if it matters”).
**Zgoda:** stała, patrz W1 („wyrażam zgodę, żeby robić wszystko, co jest konieczne w celu ukończenia tego procesu… jak są jakieś pieniądze w grze, no to zapytać się mnie”).

Zasady stałe, dla całego filmu:
- **Ludzie najważniejsi (v28).** Film opowiada o człowieku: kim był, co przeżył, jak upadł i jak się podniósł albo nie. Firmy, produkty i liczby są ważne, ale stoją obok człowieka i nigdy przed nim („ludzie chcą słuchać o innych ludziach… zawsze człowiek ma priorytet nad innymi rzeczami”).
  - **Film o temacie, nie o osobie (v75)** (np. rynek robotów): cały film prowadzi jedna ludzka kotwica, zwykle twórca firmy (np. założyciel kluczowej firmy z branży). Tytuł: Etap B2, pkt 1. Dlaczego: w filmie o rynku, a nie o człowieku, zasady filmu o osobie (ten punkt, tytuł z imieniem) nie pasują.
- **Anime:** każda perspektywa to osobne wideo 16:9 („… z perspektywy dziecka”). Prawdziwe kadry 1:1 pokazują, co się stało, a generowane ujęcia, jak to się czuło. Dlaczego: pierwsze anime brzmiało jak serwis informacyjny („to nie jest bajka”), a perspektywa dziecka działała znacznie lepiej.
- **Historia:** prawdziwe zdjęcia w 2.5D i rysunkowa postać (styl 1). Postać wychodzi ze zdjęć, wskazuje i reaguje, czasem z dymkiem z krótkim hasłem jako wirtualna postać. Pełna ilustracja tylko tam, gdzie nie ma zdjęcia. Dlaczego: ożywione zdjęcia z rysunkową postacią to rdzeń stylu.
- **Cytaty prawdziwe, bez klonowania głosu.** Bez plakietki „cytat” na ekranie.
- **Zero plakietek na ekranie (v18):** bez „ilustracja”, „cytat” i informacji, kto mówi. Plansze Twojej marki to nie etykiety, zostają („to psuje obraz”).
- **Podpisy źródeł i cytatów, dyskretne (v22).** Podpis ma być na ekranie, ale dyskretny („żeby nie odciągało … uwagi widza”). Wygląd wybrał agent.
  - **Co dostaje podpis:** każdy cudzy materiał. Klip: kanał albo program i rok („Apple, keynote 2007”). Zdjęcie: „fot. autor / agencja”. Cytowane słowa: kto, gdzie, kiedy („Steve Jobs, Stanford 2005”). Bez słów „źródło” i „cytat”.
  - **Wygląd:** jedna linia w lewym dolnym rogu, 5% od krawędzi, wysokość ok. 2% kadru (22 px przy 1080p). Biały, krycie ok. 70%, zwykła grubość, delikatny cień, bez tła. W shortach po lewej, ok. 15% od góry, poza paskami aplikacji.
  - **Czas:** pojawia się 0,4 s po materiale i znika razem z nim, ale trwa min. 2 s. Ten sam materiał w kilku ujęciach ma jeden podpis bez migania.
  - **Opis filmu:** dalej bez źródeł. Pełna lista autorów zostaje w plikach researchu. Podpis autora na ekranie spełnia art. 34 (prawo cytatu), więc przy zgłoszeniu mamy obronę.
- **Zero zdjęć ze znakiem wodnym (v26)** (Getty, Alamy itp.). Skrypt odrzuca je przy pobieraniu („nie możemy akceptować takich zdjęć”).
  - **Nagrania z aplikacji (v75)** (Douyin, Kuaishou, TikTok) z logo aplikacji i @nickiem w kadrze: bierzemy czystą kopię (Bilibili, YouTube, producent), a gdy jej nie ma, przycinamy kadr tak, żeby logo i @nick wypadły.
- **Bez filtra licencji** przy zbieraniu materiałów (prawo cytatu).

## Jak pracujemy
- **Szef i sesje (v24, v64, v2).** Kroki uruchamia i sprawdza szef, każdy w osobnej sesji. Model do zadania: tabela W2. Sesja czyta tylko `STAN.md` i wynik poprzedniego kroku, zapisuje swój wynik i kończy. Sesje i pytania: patrz W3. Do użytkownika trafiają tylko render hooka, cały film z paczką (W1) i wydatki. Dlaczego: każda sesja startuje z ok. 65 tys. tokenów instrukcji, a okienko z pytaniem blokuje sesję; jedna długa sesja potrafi urosnąć do ok. 1500 wiadomości, a każda odpowiedź wysyła całą historię od nowa.
- **Sesje nie pytają użytkownika, pyta szef.** Dlaczego: sesje zadawały pytania, na które użytkownik już odpowiedział („ty jesteś ich szefem… project managerem”).
- **Odciążenie szefa (v26)** („trzeba by spróbować większość pracy wyoutsourcować”). W pierwszych filmach agenci głównie pisali skrypty od zera (pobieranie, Wikimedia, klipy, pomiar, timeline).
  1. **Gotowy zestaw skryptów, bez modelu:** `narzedzia/wideo/`. Obejmuje research okresami, sprawdzanie linków i cytatów, rozwijanie linków Gemini, pobieranie, pomiar, klipy i timeline. Agent dopisuje skrypt tylko wtedy, gdy czegoś brakuje, i od razu dokłada go do zestawu.
  2. **Modele:** tylko tabela W2.
  3. **Jedna komenda na etap.** Np. research od mapy do sprawdzenia to jeden skrypt. Szef czyta tylko podsumowanie, nie logi.
- **Koszty (v2):** zasada stała w W2 (koszty, modele nie na stałe). **Skrypt zamiast oczu:** rozdzielczość i ostrość mierzy skrypt, model ogląda tylko finalistów. Bez czekania, decyzje do `STAN.md`: patrz W1, W3 („moją ideą jest po prostu optymalizacja kosztów bez straty jakości albo z jak najmniejszą stratą jakości”).
- **Etykiety kroków (v41, W2):** stałe: decyzje i ocena jakości, obrazy, odsłuch dźwięku, zalogowana przeglądarka; wymienne (skrypt sprawdza): sceny rozdziałów, podmiana i obróbka głosu, miniaturki, montaż shortów, dopasowania; obojętne: krótkie teksty, łączenie researchu, pierwsze sito klatek.
- **Na próbę** (tytuł, opis, tagi oraz wybór momentów shortów): Gemini robi to obok szefa, porównujemy wyniki i zostaje lepszy. Decyzja w przeglądzie po filmie.
- **Tempo: jeden film, wiele wątków (v43).** Jeden film od początku do końca, potem następny („żeby film, który robimy aktualnie, robić wielowątkowo… żeby szybciej ten film powstawał”).
  - Na starcie filmu szef rozpisuje, co od czego zależy. Kroki, które nie czekają na swój wynik, idą naraz. Np. po timeline'ie: nagranie gospodarza, karta postaci i obrazy (Codex), muzyka, pobieranie klipów; w trakcie renderu: miniaturki, paczka publikacji, shorty.
  - Codex i Gemini mają osobne limity, więc pracują jednocześnie. Uruchomienia `agy`: patrz W4.
  - **Gemini nigdy nie czeka (v45).** Gdy Codex robi sceny, Gemini bierze kroki tekstowe, które nie czekają na render: szkic paczki publikacji (tytuły, opis, tagi, hasła miniaturek; czasy rozdziałów po renderze) i pomysły na shorty. Sam Codex też pracuje wielowątkowo (kilka rozdziałów naraz), więc film nie staje, gdy Codexowi skończy się limit.
  - **Sceny rozdziałów u Gemini: skrypt pętli do zbudowania (v45).** Gemini nie uruchamia kontroli (W4). Skrypt: Gemini pisze `sceny_rN.py`, skrypt uruchamia `przygotuj.py`, `film.py --czasy`, `kontrola-tempa.py` i odsyła błędy, aż przejdzie, bez szefa. Potem test na jednym rozdziale obok Codexa (W2), a po teście rozdziały dzielimy między oba.
  - Ulepszenie procesu znalezione w trakcie filmu nie cofa zrobionych części, wchodzi od następnego filmu („nie możemy w nieskończoność iterować”).
  - Wąskim gardłem zostaje użytkownik (akceptacje, nagranie). Mimo to zostaje jego głos zamiast 100% lektorki AI (krok 11).
  - Kilka filmów naraz (taśma: film N w montażu, N+1 w researchu) dopiero po kilku wypuszczonych filmach.

## Kroki

### Etap A, test (jeden krok = jeden wynik)

**1–2. Research (historia i materiały).** Wynik: jeden research ze znacznikiem, kto co znalazł. Model: W2.
- **Kilka narzędzi naraz, szef decyduje (v23)** („jak zrobimy research za pomocą paru narzędzi, to powinien on się lepiej pokryć”). Najpierw szukamy szeroko, bez tezy, a pomysł na film wynika z materiału (jak u dokumentalistów). W poleceniu: „pomiń najbardziej znane, szukaj mniej oczywistych”. Dlaczego: w teście na jednym z filmów Codex znalazł 21 z 26 zdjęć z początków, a 17 z nich tylko on.
- **Zakres:** (1) historia: oś czasu, fakty, źródła; przy zdarzeniu także pogoda i pora dnia z nagrań. (2) materiały: zdjęcia, wideo i krótkie fragmenty z timestampami; przy każdym autor i źródło.
- **Z zapasem (v12).** Zbieramy dużo więcej, niż trzeba, a potem tniemy do najlepszego, tak jak robią ludzie. Nadmiar daje lepsze ujęcia, a czasem nowy wątek, który rozbudowuje scenariusz („researchujemy multum zdjęć, multum wideo… i później wybieramy najlepsze”). Dlaczego: scenariusz powstawał po researchu zdjęć, więc używaliśmy zdjęć, które mieliśmy.
- **Cytaty z YouTube, więcej (v10).** Filmy z bohaterem szukają Gemini i yt-dlp (v23). Z transkryptów (`narzedzia/yt-transkrypcja`) wybieramy pasujące zdania, wycinamy krótkie klipy i wstawiamy je do filmu.
- Etapy:
  1. **Mapa tematu (Gemini):** okresy życia, kluczowe zdarzenia i ludzie. **Zakres według tematu (v70):** film o jednej historii = research tej historii i tego, co z życia bohatera i firmy warto pokazać widzom; film o całym życiu = całe życie, ale bez schodzenia w szczegóły. Szef zatwierdza ją i robi z niej brief: okresy, czego szukamy (fakty, zdjęcia, wideo, wywiady, „co zaskakuje”) i jeden format wyniku dla wszystkich.
  2. **Szeroki research,** równolegle i bez podglądania się nawzajem:
     - Gemini (główny): fakty i oś czasu, zdjęcia, wideo, wywiady i wystąpienia z najlepszymi momentami i czasami. Jedno uruchomienie na okres.
     - Codex (uzupełnienie): te same okresy, czyli fakty, oś czasu, zdjęcia, archiwa (także Wayback).
     - yt-dlp (skrypt, bez modelu): wyszukiwanie po hasłach z briefu i transkrypty znalezionych filmów.
  3. **Momenty z transkryptów:** Gemini czyta transkrypty i wskazuje najlepsze fragmenty z czasami. Szef ich nie czyta.
     - **Wariant „z materiału” (v75),** gdy materiał jest niemy, obcojęzyczny albo YouTube blokuje napisy: zamiast transkryptów krótka lista filmów pobrana w 360p (tylko braki w bibliotece, W9) jeszcze przed scenariuszem, stykówki (`materialy/stykowki.py`), sito klatek Gemini (model: W2), a dla wywiadów transkrypt Whisperem (jak w etapie 5, v74). Dlaczego: w przykładowym filmie materiał był obcojęzyczny i często niemy, a YouTube blokował IP; z materiału wyszły 504 momenty.
  4. **Sprawdzenie skryptem, bez modelu:** czy linki działają, czy cytat jest w transkrypcie i w którym momencie pada, powtórki, rozdzielczość. Obowiązkowe. Gemini przez Antigravity: patrz W4.
  5. **Pobieranie bez blokad (v35):** najpierw biblioteka materiałów (W9, v76). Linki Gemini (przekierowania `vertexaisearch…`, wygasają) rozwijamy skryptem zaraz po researchu (`research/rozwin-linki.py`). yt-dlp z silnikiem JS (deno + `yt-dlp[default]`), inaczej widzi tylko część formatów. Transkrypty z przerwami od pierwszego filmu (v86). **Po blokadzie napisów bez ponawiania (v74, v86):** od razu pobieramy sam dźwięk filmów z krótkiej listy (te, z których bierzemy cytaty i momenty), robimy transkrypt sami Whisperem **large-v3** (najdokładniejszy, `faster-whisper`, z czasami słów), a po sprawdzeniu transkryptu kasujemy dźwięk, żeby nie zostawały śmieci („lepiej pobrać to audio, zrobić transkrypt samemu i potem usunąć”). Dlaczego: w poprzednich filmach YouTube zablokował napisy po ok. 15 filmach, a 3,5 h ponowień nic nie dało. Gdy Whisper liczy na procesorze, large-v3 trwa mniej więcej tyle, co nagranie: puszczamy go w tle. Wikimedia przez API co ok. 3 s, tylko oryginał albo standardowa szerokość miniatury (np. 1920; inna daje 429). Klipy: cały film w 360p i cięcie ffmpeg (`materialy/klipy-calosc.py`), bo `--download-sections` często kończy się timeoutem.
  6. **Szef decyduje.** Fakt, który Gemini i Codex znalazły niezależnie, jest potwierdzony. Szef sprawdza tylko fakty z jednego źródła albo sprzeczne i łączy wszystko w jeden research.
- **Strony blokujące boty:** najpierw Codex (Playwright). Gdy go blokują, wchodzi agent przeglądarki (W2) w prawdziwej przeglądarce użytkownika, nigdy szef. Przy brakach w ujęciach ten sam porządek: najpierw Gemini, potem Codex, potem agent przeglądarki (v23).
- Research ocenia szef; użytkownik widzi jego efekt dopiero w renderze hooka (v75). Po filmie liczymy, czyje materiały weszły do filmu, i według tego poprawiamy podział pracy.

**3. Mapa sytuacji,** tylko gdy dotyczy: trasy, pozycje, skąd patrzy kamera. Zadanie dla modelu bez kontekstu szefa (W2).

**4. Scenariusz tekstowy całego filmu** (wszystkie rozdziały): co mówi lektor i w jakiej kolejności. Szkic, potem recenzja i poprawka szefa (W2).
- **Obraz do zdania:** prawdziwe zdjęcie z tego właśnie czasu. Gdy go nie ma, porządek z kroku 4a: podobne zdjęcie, potem ilustracja w stylu filmu (może być często, to buduje klimat). Nigdy współczesne zdjęcie w miejscu przeszłości, chyba że lektor mówi „dziś”. Przebitki dochodzą przy renderze.
- **Hook, czyli pierwsze 75–90 s (v28, v49).** Początek jest zrobiony inaczej niż reszta filmu, bo ma przekonać widza, żeby został.
  - Pierwsze 20–30 s są dynamiczne: szybkie fragmenty z filmu, najlepiej prawdziwy głos bohatera (zmiana obrazu co ok. 1,5–2,5 s, jak w shortach).
  - **Głos od pierwszej klatki, bez luk (v75).** Luka w głosie dłuższa niż 1 s blokuje render. Jedyny wyjątek: jawnie oznaczone ujęcie muzyczne, czyli wideo z ruchem (nie zdjęcie, nie plansza), najwyżej 3,5 s, z głosem przed nim i po nim (np. dynamiczna scena w ruchu). Zdjęcie bez głosu w hooku to zawsze błąd. Brakujący klip bohatera nie zostawia ciszy: to miejsce czyta lektorka. Pilnuje tego kontrola przed renderem (Etap B, pkt 5). Dlaczego: w poprzednim filmie ponad 20 s hooka było samych zdjęć i muzyki („You can't put the photo without a voice in the hook. It's a grave mistake”).
  - Potem krótko o człowieku: jego łuk (np. wizjoner, prawie upadł, podniósł się) i pytanie, na które film odpowiada.
  - Na końcu obietnica, co widz zobaczy. Dopiero wtedy wchodzi chronologia rozdziałów.
  - Hak oparty na firmie albo liczbie (np. „ktoś sprzedaje półtora miliona akcji”) nie wystarcza.
  - **Wzór (ok. 75 s, v29; z dodatkami z v43 do 90 s):**
    1. 0–25 s: szybki montaż 5–6 urywków po 2–4 s z prawdziwym głosem bohatera (tylko cytaty sprawdzone w transkrypcie), pod nimi szybkie obrazy z całego życia.
    2. 25–60 s: o człowieku krótkimi zdaniami: łuk życia (np. oddany przy urodzeniu, wyrzucony z własnej firmy, wraca, przegrywa z chorobą) i o czym jest film. Mówi głównie lektorka; gospodarz najwyżej 1–2 kwestie, razem ok. 15 s (v40, krok 11).
    3. 60–75 s: obietnica, czyli 3 szybkie zapowiedzi mocnych momentów filmu.
  - Dotychczasowy hak „na fakcie” przenosimy do środka filmu, tam gdzie pasuje.
  - Każdy urywek głosu bohatera to jeden ciągły fragment, sprawdzony w transkrypcie; nie sklejamy słów z różnych miejsc (v35).
  - Tekst i wybór urywków: szkic, potem poprawka szefa. Na timelinie hook to pierwsza karta.
- **Początek i koniec jak w kinie (v43)** („przenosimy właśnie to kino na YouTube'a… ta plansza dodaje takiego klimatu”). W kinie najpierw logo studia, potem prolog, potem plansza tytułowa. U nas:
  1. Hook według wzoru, od pierwszej sekundy filmu (v49), z dwoma dodatkami z kanału „Nie wiem, ale się dowiem”:
     - „Tylko że…”: co wszyscy myślą o bohaterze, a jaka jest prawda. Ten zwrot pada w pierwszej minucie w każdym z 3 sprawdzonych filmów.
     - Otwarta pętla: scena albo pytanie z hooka, do których wracamy w środku filmu („zapamiętaj to, wrócimy do tego”).
  2. Plansza Twojej marki „Twój kanał przedstawia” zaraz po hooku (v49; opis w „Plansze kanału”). Klik play na planszy rusza rozdział 1. Plansza na samym początku gubi uwagę („będzie gubić uwagę”), więc wchodzi za hook. Mocne kanały robią tak samo: najpierw hook, logo potem. Limit ok. 3 s z v43 nie obowiązuje: spokojniejsza wersja ma 7,2 s.
  3. Bez osobnej planszy tytułowej (v49), bo widz już zna tytuł.
  4. Rozdziały, w środku prośba o komentarz z plakietką środkową. Na końcu plansza Twojej marki.
  - Długości wstępu z kanału-wzoru (2–4 min) nie kopiujemy: tam temat to spór z sondą uliczną, biografia tyle nie uniesie.
- **Prośba o komentarz (v43).** Raz na film, w środku, po pierwszym mocnym momencie, nigdy w hooku. Mówi gospodarz, 2 zdania, ok. 10 s, np.: „Napisz w komentarzu w 8 słowach, o kim ma być następny film. Mnie to bardzo pomaga w rozwoju kanału, a Ciebie nic nie kosztuje”. Drugie zdanie autor mówi szczerze, wprost do widza. Bez obietnic, co stanie się z propozycjami. Dlaczego: („to jest zobowiązanie… a my nie mamy teraz wyświetleń”). To jedna z kwestii gospodarza na timelinie (v41). Pod nią plakietka środkowa (v48).

**4a. Lista ujęć pod scenariusz** (v12): zdanie po zdaniu, co mówi lektor → co wtedy widać. Szkic, braki, dopasowanie do scen (W2); pobieranie (najpierw biblioteka, W9) i pomiar skryptami. Od v32 musi spełniać „Kontrolę przed renderem” (Etap B: mapa ≥ 6 s, klip bez nakładek, osoba przedstawiona przy pierwszym pojawieniu się, głos w hooku bez luk).
- Miejsce: mapa albo jej animacja. Data albo liczba: plansza. Rzecz albo osoba: jej zdjęcie, dokładnie wtedy, gdy pada nazwa.
- Obraz idzie za scenariuszem, nie za tym, co akurat leży w researchu. Dlaczego: w poprzednim filmie lektor mówił „San Jose”, a San Jose nie było widać, bo używaliśmy tylko zdjęć z researchu (v2).
- **Kontrola wzrokowa na stykówkach (v35)**, po metadanych: znak wodny i data zdjęcia (czy jest z lat rozdziału; np. postać ze starszych lat w scenie z młodości albo współczesne zdjęcie miejsca opisanego jako lata 70.). Pierwsze sito (model: W2) ze stykówką i latami rozdziału (`materialy/stykowki.py`). Gemini ufa dacie z opisu i coś przeoczy, więc szef i tak ogląda wszystkie zgłoszenia i stykówki.
- **Obrazy wybiera automat, użytkownik nie wybiera zdjęć (v8, v75): wybór jest ostateczny.** Braki dosłukujemy celowo, z kilkoma kandydatami na ujęcie, i bierzemy najlepszego. Przy słabym albo brakującym zdjęciu porządek jest stały: 1) lepsze zdjęcie z tej samej sytuacji; 2) podobne: ta sama osoba, to samo auto, ta sama epoka (np. inne zdjęcie bohatera w tym samym aucie zamiast konkretnego wyścigu); 3) dopiero potem ilustracja, animacja mapy albo plansza. Zostaje kontrola szefa (tu i w kroku 8) i darmowe sprawdzenia skryptem (ostrość, rozdzielczość, powtórki), bez drugiego agenta do sprawdzania. Dlaczego: ręczny wybór zdjęć z 270 scen męczył, a przy podobnym zdjęciu widz nie zauważy różnicy („the viewers will not see the difference”).
- **Tempo obrazu (v13, zastępuje v10):** obraz idzie w tempie ludzkiej głowy. Widz musi zdążyć załapać każdą nową rzecz, np. gdzie na mapie jest miasto, ale ekran nigdy nie stoi („obraz dla widza musi być dynamiczny… coś musi się dziać”).
  - Wideo to warstwy: zdjęcie lub wideo, grafika, rysunek, postać, napisy. Tło może stać długo, a w tym czasie warstwy dochodzą, znikają albo się ruszają. Przykład zabawy: papierowy napis, potem wchodzi papierowa postać i skreśla albo wyrzuca jakiś element.
  - Formy i czasy wybiera agent. Ma próbować nowych form, a nie kopiować przykład.
  - Rysunkowy bohater pojawia się na chwilę, nigdy cały czas („24/7 stać nad tym filmem, to będzie lipa”).
- **Wzorzec i narzędzia (v14):** każdy kolejny film ma być co najmniej tak dobry jak zaakceptowany rozdział wzorcowy.
  - Lista ujęć w formie z `lista-ujec.md`: scena → tło, które stoi → warstwy wchodzące na słowo.
  - Wartości z wzorca na start, agent może je zmienić: tło 5–12 s na temat, nowa rzecz stoi ok. 2,5 s, nigdy dłużej niż 3–4 s bez zmiany warstwy. Film może urosnąć przez pauzy, tekst zostaje.
  - Mapy: kafle na każdym poziomie zbliżenia (ostre), pinezka widoczna już przy oddaleniu, trasa rysuje się na oczach widza.
  - Silnik do skopiowania: katalog `silnik/` (montaż, warstwy, mapy, słowa, lektor, muzyka, arkusz).

**5. Timeline (skrypt), bez użytkownika (v75).** Plan całego filmu sprawdza szef; STOP-u użytkownika nie ma, dalej od razu nagranie gospodarza, obrazy i render testowy hooka (krok 12).
- **Cały film w docelowej długości**, nie sam rozdział testowy. Długość timeline'u = długość filmu; zmiana długości = poprawiony timeline. Dlaczego: jeśli film ma trwać 30 min, timeline na 2,5 min nie jest gotowy („jeżeli 30 minut ma trwać film, to znaczy, że timeline nie jest gotowy”).
- **Idea filmu = karty rozdziałów** (v27, v28). Każdy rozdział to jedna karta: jedno zdjęcie z rozdziału, tytuł, czas i jedno zdanie o tym, co rozdział pokazuje; punkty, sceny, tekst lektora i głos pod kartą. Na kartach szef łapie np. za krótki początek. Zdanie i zdjęcie wybiera Gemini (model: W2).
- **Kwestie gospodarza oznaczone na timelinie** (v41): przy karcie rozdziału widać, ile mówi gospodarz, więc od razu widać, czy rozkład z v40 (krok 11) się zgadza.

**6. Karta postaci (i aut):** stały wygląd. **Każda zmiana wyglądu z researchu dostaje swój wygląd na karcie (v35)**, nie tylko epoka: np. ogolona głowa po podróży, broda, okulary, siwe włosy, wychudzenie. Lista zmian wyglądu powstaje z researchu przed promptami. Dlaczego: gdy karta postaci ma tylko ogólny opis epoki (np. „lata 70. = długie włosy”), ilustracja sceny po zmianie wyglądu wychodzi błędnie.

**7. Obrazy (Codex):** postacie, czyste tła, kadry. Anime w stylu 3, historia w stylu 1. **Kilka workerów naraz** (v21): patrz W5. Grafiki nie mają osobnej akceptacji, bo styl jest zatwierdzony.

**8. Kontrola obrazów:** twarze, kierunki, auta, pogoda, **wygląd postaci zgodny z datą sceny** (v35). Pierwsze sito (model: W2), potem szef ogląda wszystkie. Odrzucona wersja obrazu nigdy nie wchodzi jako zapas w kodzie (`przygotuj.py`): do czasu poprawki stoi plansza. Przed wysłaniem ta sama sesja ogląda klatki: czy obraz pasuje do zdania i czy nic nie wygląda na zepsute, np. źle wklejony produkt (v12).

**9. 2.5D (skrypty):** warstwy, kamera, żywe elementy. Auta i słupy ze stałą głębią.
- Wycinanie ludzi (rembg) na zdjęciach ze sceny i tłumu się myli (potrafi wyciąć rekwizyt zamiast postaci), więc takie zdjęcia idą płasko z ruchem kamery (v35).
- **Zdjęcia produktów** (karty, chipy, płytki) nie idą w zwykłe 2.5D, bo źle wyglądają (v11). Scenografia ze stołem też wyglądała sztucznie, więc od v13: zdjęcie z lekkim ruchem albo odbitka.

**10. Muzyka (v30, skrypty i odsłuch).** Najpierw wspólny folder muzyki (patrz W11, v75). Poza nim **domyślnie gotowe utwory z darmowej biblioteki**, najpierw YouTube Audio Library (bez roszczeń na YouTube).
1. Kandydaci (model: W2): 3 utwory na rozdział i motyw przewodni. Przy anime 3 wersje do wyboru uchem.
2. Pobranie: agent przeglądarki (W2) w Brave użytkownika (zalogowane Studio), bo biblioteka jest w zalogowanym Studio. Gemini i Codex tego nie zrobią, bo nie mają dostępu do zalogowanej przeglądarki.
3. Odsłuch (W2) ocenia nastrój, tempo i dopasowanie do rozdziału. Podglądy po 60 s, porcjami po 10 (`materialy/muzyka-podglad.py`). Pod głos wybieramy utwory bez głośnej perkusji (v35).
4. Obróbka: skrypt mierzy głośność, przycina, zapętla i przycisza pod głosem.
5. Decyzja: szef na podstawie odsłuchu (zostaje albo szukamy dalej).
- **Pod lektorem muzyka jest wyraźnie cicha (v86):** ok. 2 dB ciszej niż 19 dB pod głosem z v40, w hooku ok. 5 dB ciszej; po sklejeniu filmu uruchamiamy `render/hook_ciszej.py` (`sklej.py` tego nie robi). Dlaczego: w poprzednim filmie muzykę trzeba było ściszać 3 razy. Poziom sprawdzamy na całej długości, nie tylko na początku (v10); wyrównane też głośne fragmenty samego utworu. Dlaczego: w teście poprzedniego filmu muzyka była za głośna w drugiej połowie.
- Bez logowania (Pixabay, Incompetech) da się całkiem bez szefa, ale Pixabay czasem łapie fałszywe roszczenia Content ID, a Incompetech wymaga podpisu autora w opisie.
- Lyria (Google, Vertex AI, płatna, kilka zł) tylko tam, gdzie nic nie pasuje. Alternatywa na przyszłość: ElevenLabs Music (soundtracki); na razie nie używamy.

**11. Głos.** Lektorka Gemini TTS (Aoede), każde zdanie sprawdzone transkrypcją; ok. 20% tekstu czyta użytkownik jako gospodarz (v17, v40). Dlaczego: Gemini TTS jest wyraźnie lepszy od głosu systemowego („o wiele lepszy od tego Windowsowego”), ok. 1 zł za 15 min, a do timeline'u wystarcza darmowy głos, dopóki nie ma budżetu.
- **Użytkownik czyta część tekstu** (v17). Dlaczego: przy dużym udziale lektorki AI film może dostać oznaczenie AI i mniejsze zasięgi. Wynik researchu: YouTube nie ma progu procentowego, a sama etykieta AI według YouTube nie obniża rekomendacji. Start: **ok. 20% długości filmu** (np. 2–4 min przy 10–20 min; v70), rozkład niżej. Lektorka AI prowadzi chronologię. Bez podpisów na ekranie (v18; research proponował podpisy, użytkownik odrzucił). Każdy głos ma stałą rolę: gospodarz w 1. osobie (pytanie, opinia, wniosek), lektorka w 3. osobie (fakty). Zmiana głosu tylko na granicy fragmentu, nigdy w środku zdania. Po 2–3 filmach sprawdzić utrzymanie widzów przy zmianach głosu.
- **Nagrywarka (v36, v37, v39, v42, v44, v47):** nagranie gospodarza zaraz po timeline'ie (v75: bez akceptacji użytkownika), segmentami, `python narzedzia/wideo/nagrywarka-lektor/serwer.py <folder filmu>`, pliki w `06-produkcja/nagranie/nagrania/<segment>.wav`. Montaż głosu (v39) według `nagrania/montaz.json`. Szczegóły działania, docinanie i montaż: dokumentacja nagrywarki lektora.
- **Przed nagraniem (v75):** szef wpisuje wymowę `{…}` przy każdej obcej nazwie (np. pinyin po polsku), a lista „Przed nagraniem” w nagrywarce pokazuje rozbieg, czyli głos lektorki przed nagraniem (kod zmienia sesja nagrywarki, W9). Dlaczego: w poprzednim filmie lektor nie znał wymowy obcego nazwiska, a rozbieg zobaczył pierwszy raz w trakcie nagrania.
- **Rozkład głosu gospodarza (v40):** użytkownik dopiero uczy się mówić jako lektor, a pierwsze 30 s decyduje, czy widz zostanie. Dlatego:
  - **Hook:** gospodarz 1–2 krótkie kwestie w 1. osobie, razem max ok. 15 s; resztę mówi lektorka. **Przejścia:** 1–2 zdania (np. pytanie otwierające rozdział). **Środek:** dłuższe komentarze po 30–60 s, ok. 1 na 5 min filmu (v70). **Koniec:** wniosek 60–90 s. Udział razem dalej ok. 20%.
  - Głos zmienia się tylko na granicy myśli, nigdy w środku wątku. Kontrola przed renderem ma ostrzegać przy zmianie głosu częściej niż co ok. 5 s i przy kwestii gospodarza bez 1. osoby (do dopisania w `kontrola-tempa.py`).
  - Lektorki nie przyspieszamy (TTS brzmi sztucznie); dynamikę hooka dają krótkie zdania i szybkie cięcia.
  - Nagranie: najpierw środek i koniec, hook na końcu sesji (głos rozgrzany).
  - Po 3–4 filmach przegląd: jeśli głos się ułożył, gospodarz może mówić w hooku więcej.
  - („ja nie mówię przez minutę ciągle, tylko powiedzmy 1-2 zdania… dłuższe kwestie… głębiej w tym filmie… naturalnie wyćwiczę się”).
- **Obróbka i odsłuch (v40):** po pocięciu `narzedzia/wideo/glos/podziel-segmenty.py` sam obrabia głos: HPF 80 Hz, −3 dB @ 350 Hz, +1,5 dB od 4 kHz, de-esser 5–8 kHz, łagodne plozje i kliki, kompresja 3:1; gospodarz **1,5 dB ciszej niż lektorka** (2,5 dB: chował się w miksie); naturalne pauzy z nagrania (`nagranie/pauzy.json`, silnik bierze 0,3–1,5 s). Przy każdym teście odsłuch (model: W2) jak realizator: poziom muzyki, głos, tempo. Przy zmianie głosu z lektorki na gospodarza co najmniej 0,6 s przerwy. Ocena Gemini waha się między odsłuchami (raz „za cicho”, raz „za głośno”), więc poprawiamy najwyżej 1–2 razy małymi krokami, potem decyduje ucho użytkownika. Po filmie użytkownik dostaje **3 wskazówki do następnego nagrania** (np. dłuższa pauza przed puentą). Szef sprawdza wynik.
- **Nagranie prośby o komentarz** (2 zdania jednym ciągiem): patrz „Plansze kanału”.

**12. Render testowy hooka, 16:9, po pełnym timeline'ie (skrypt): pierwszy przegląd użytkownika (W1, v75). STOP i akceptacja użytkownika.**
- **Pełny dźwięk już na teście (v75):** pod każdym ujęciem tło i efekty według W11, nie same głos i muzyka. Dlaczego: w teście hooka poprzedniego filmu ujęcia pod lektorką były nieme.
- **Muzyka hooka do oceny użytkownika już tutaj (v72);** poprawiamy, aż zaakceptuje. Dlaczego: w poprzednim filmie muzykę hooka zmienialiśmy 5 razy i więcej, ostatni raz po ocenie całego filmu.

### Etap B, produkcja (po akceptacji hooka)
- Sceny rozdziałów (`sceny_rN.py` w pętli z `kontrola-tempa.py`; najpierw jeden rozdział porównany z rozdz. 1, szef ocenia). Render rozdziałów z timeline'u, podpisy źródeł (patrz „Czym jest film”) i miks skryptami. Przed wysłaniem arkusz klatek co 1–1,5 s (tempo i wygląd); szef przegląda arkusz.
- Cięcia pod głos, zgrane z czasem słów z transkrypcji (v12). Miks -14 LUFS, kontrola końcowa.
- **Kontrola przed renderem (v32): skrypt, nie dobra wola.** Skrypt `narzedzia/wideo/render/kontrola-tempa.py` sprawdza definicję scen przed każdym renderem i **zatrzymuje render**, gdy któraś zasada jest złamana. Agent poprawia sceny, aż kontrola przejdzie. Wynik kontroli dołączamy do raportu. Dlaczego: zasada z v13 o mapach była zapisana, a mapa i tak dwa razy była za krótko.
  1. **Mapa:** stoi co najmniej 6 s, a pinezka albo trasa co najmniej 4 s, zanim cokolwiek ją zasłoni lub zmieni. Przy kilku miejscach na jednej mapie każde dostaje swoje 4 s („widz nie ma nawet czasu przyjrzeć się tej mapie”).
  2. **Klip z wypowiedzią:** leci w całości na pełnym ekranie. Żadnej ilustracji ani zdjęcia na klipie ani w jego trakcie (dozwolony tylko podpis źródła). Klip krótszy niż 3 s nie wchodzi albo łączy się z sąsiednim; wyjątek: urywki w montażu hooka od 2 s (v66). Dotyczy też hooka: dynamika z cięć między klipami, nie z obrazów nakładanych na klip („to nie jest TikTok, to jest dokument”).
  3. **Każda osoba jest przedstawiona przy pierwszym pojawieniu się:** lektor mówi, kim jest („Paul Jobs, przybrany ojciec”), albo na ekranie wchodzi karta z imieniem i rolą, gdy pada imię. Skrypt sprawdza pierwsze wystąpienie każdego imienia w tekście i kartach („jak pojawia się Paul Jobs, to ja nie wiem, kto to jest”).
  4. **Warstwy świeże (v35):** `przyg.py` zapisuje przy każdej warstwie jej źródła, a render staje, gdy warstwa używana w scenach jest starsza niż jej obraz źródłowy. Poprawkę obrazu zgłaszamy jako zrobioną dopiero po obejrzeniu klatki z gotowego pliku w czasie tej sceny. Dlaczego: w poprzednim filmie render wziął warstwę sprzed 5 minut, a raport mówił „wstawiony”.
  5. **Głos w hooku (v75):** głos zaczyna się w pierwszej klatce, a luka dłuższa niż 1 s zatrzymuje render i skrypt podaje jej czas; przepuszcza tylko ujęcie oznaczone jako muzyczne (zasada: krok 4, hook). Do dopisania w `kontrola-tempa.py` (sesja narzędzi).
  6. **Karty z nagłówkami artykułów (v86, v87):** najwyżej 1 na ok. 30 s, każda ≤ 4 s; przy przekroczeniu skrypt tylko ostrzega, szef ocenia, a plansza z tekstem może zostać. Dlaczego: w poprzednim filmie dwa rozdziały przekroczyły limit bez sygnału, a twarda blokada nie powinna zatrzymywać renderu dla samej planszy z tekstem.
- **Render na GPU** (v31): patrz W7. Ile renderów naraz: `FILM_RENDERY` (domyślnie 7).
- **Render scenami** (v16): `silnik/odcinki.py` przelicza tylko zmienione ujęcia, a `silnik/sklej.py` składa film bez ponownego kodowania. Poprawka jednej sceny nie wymaga renderu całości.
- **Plansze kanału (v48).** Trzy gotowe plansze, te same w każdym filmie; wyglądu i dźwięku nie projektujemy od nowa.
  - **Start (7,2 s), zaraz po hooku (v49):** hook kończy się wyciemnieniem, z czerni wyłania się przyciemnione 1. ujęcie rozdziału 1 i kamera dojeżdża do jego kadru. Plakietka, „Twój kanał” wpisuje się z klikami klawiatury, kursor myszy zaznacza napis, Delete, plakietka zamienia się w przycisk play, klik i rusza rozdział 1 od klatki po swoim rozjaśnieniu. Tło: ta klatka rozdziału 1, bez napisów. **Rozdział 1 zaczyna się od mapy z przybliżeniem na miejsce akcji (v50).** Wtedy plakietka stoi na przyciemnionej mapie, a po kliku play kamera wjeżdża w miejsce (np. zachodnie USA → San Francisco). Inne pierwsze ujęcie tylko z powodem.
  - **Środek, pod prośbą o komentarz (ok. 11 s):** po pierwszym mocnym momencie, na końcu sceny z klipem, tuż przed wyciemnieniem rozdziału (plansza zastępuje ogon sceny, potem rozdział dokańcza wyciemnienie). Klip płynnie zwalnia do zatrzymania, obraz się przyciemnia, napis filmu gaśnie po ostatnim słowie. Logo rozwija się w plakietkę, obwódka awatara świeci w rytm głosu, przy „w komentarzu” plakietka zamienia się w pole komentarza z podpowiedzią. Po drugim zdaniu zwija się do logo, a film rusza dalej od tej samej klatki.
  - **Koniec (5,2 s), po ostatniej scenie:** plakietka składa się na nuty pianina, potem wyciemnienie. Tło: ostatnie ujęcie filmu.
  - **Dla nowego filmu** robimy tylko tła i nagranie prośby (nagrywarka lektora, 2 zdania jednym ciągiem; sprawdź transkrypcją bez podpowiedzi, czy padło „w komentarzu”, bo potrafi wypaść). Skrypty i polecenia: `narzedzia/wideo/plansza/` (README). Wynik to MP4 bez dźwięku i WAV tej samej długości, a silnik filmu wkleja je bez ponownego renderu.
  - **Licencja dźwięków:** klawisze, mysz i pianino to próbki z darmowego ElevenLabs (bez licencji komercyjnej). Przed monetyzacją podmienić na nagrania użytkownika albo próbki z płatnego planu (zgoda, W1).
- **Przybornik ujęć** (v19): rodzaje ujęć, których agent MOŻE użyć, gdy pasują. Nie musi. Długi film składa się z „klocków” w różnych stylach. Po każdym filmie, w którym użytkownik pochwali jakieś ujęcie, dopisujemy je tutaj.
  - **Plansza słowo po słowie.** Jasne, gładkie tło, duży szeryfowy tekst. Wypowiadane słowo zmienia kolor z szarego na czarny dokładnie w chwili, gdy pada (czasy słów z transkrypcji, jak przy cięciach z v12). Kolory można zmieniać pod film. Kiedy pasuje: gdy słowo musi wybrzmieć, czyli kluczowe zdanie, teza albo zdanie gospodarza (głos użytkownika). Cisza obok pozwala wybrzmieć wadze i powadze tego, co się mówi („cisza ma moc”). Przed planszą albo po niej może być chwila ciszy. Rzadko, np. 1–3 razy na film po kilka sekund, bo cały film w tym stylu („będzie brzydki”).

### Etap B2, publikacja na YouTube (v15)
**Film oddajemy razem z gotową paczką publikacji (v51).** Paczka powstaje w trakcie renderu, a użytkownik w jednym przejściu ocenia film, wybiera tytuł i miniaturki i od razu można wrzucać („patrzę, film jest dobry… i ja już chcę wtedy go publikować”).

**1. Paczka publikacji** w `07-publikacja/` filmu: tytuł (clickbaitowy, krótki lub średni, tylko prawdziwe fakty); opis pod SEO (1–2 zdania z hasłami widoczne przed „więcej”, 2 puste linie, akapit o historii, rozdziały z czasami, hashtagi); tagi, język polski, „nie dla dzieci”, „zmienione treści: Nie” (rysunki). Źródeł nie podajemy w opisie, bo są dyskretnie na ekranie (v22).
- **Tytuł w formacie „Imię Nazwisko. Jedno zdanie.” (v52).** Zdanie zostawia otwarte pytanie: widz ma nie wiedzieć, o co chodzi, i chcieć się dowiedzieć. Najlepiej przez niedopowiedzenie (v53). Wszystkie propozycje w tym formacie.
  - **Film o temacie (v75):** „Temat. Jedno zdanie.” zamiast imienia i nazwiska, np. „Humanoidy z Chin. Co potrafi robot za około 17 tys. zł?”.
- **Opieramy się na tym, z czego bohater jest znany (v52).** Tytuły, pierwsze zdanie opisu, tagi i hashtagi bez rzeczy, których widz nie zna („ludzie będą wiedzieć, że to jest Steve Jobs, że to jest Apple i że to jest iPhone… wokół tego musimy bazować”).
- **Obcych nazw nie odmieniamy** w tytule, opisie, tagach i na miniaturkach. Dlaczego: inaczej ludzie nie rozpoznają nazwy („ludzie nie będą wiedzieć, o co chodzi”).

**2. Miniaturki (stan v83).** Przed startem szef sprawdza limit Codexa; mały → rezerwa z W2 (v86). Dlaczego miniaturki z wyborem: miniaturka to najważniejsza część filmu („najważniejsza de facto część filmu”). Lista to stan aktualny (v66); starsze zasady są w historii zmian.
1. **Ile (v51):** co najmniej 6, może być więcej; styl jest ustalony (v69, pkt 6–7), warianty to różne hasła, emocje i kadry w tym stylu. Użytkownik wybiera najlepsze, do testu YouTube „Testuj i porównaj” idą maks. 3 (wymaga funkcji zaawansowanych kanału).
2. **Po co (v52):** ma przykuć uwagę. Na każdej bohater filmu, rozpoznawalny od razu (nie dziecko ani ktoś inny w jego miejsce), i rzecz, z której jest znany, najlepiej logo (np. Apple), o ile marka jest znana w Polsce (pkt 8). Hasło clickbaitowe, krótkie (np. „SPRZEDAŁ Apple”). Nie: tematy, których widz nie kojarzy (niszowe projekty, inna osoba jako główna), słabe zdjęcie tła.
3. **Twarz (v55, zasada ważna):** duża, ostra, odcięta od tła, z wyraźną emocją pasującą do hasła. Dlaczego: mózg ma osobną sieć do twarzy, strach wyłapuje po 88 ms, mimikę naśladujemy w 0,5 s (badania mimiki i tonu głosu). Mina musi pasować do hasła: uśmiech przy „WYRZUCILI” to błąd (v56). Układ „twarz na pół kadru po prawej, napis po lewej”, tło zawsze z głębią, nigdy płaskie.
4. **Tło (v53, v58):** robi większość miniaturki. To coś, co widz zna od razu: logo marki, słynny produkt, znane miejsce, z głębią (okna, budynek nocą, siedziba firmy). Zwykłe zdjęcie przedmiotu w muzeum, rozmyty telefon albo puste pole („widza nie obchodzi”). Znajomość tła od razu mówi widzowi, że to coś dużego.
5. **Głębia (v16, research w `07-publikacja/research-glebia/`):** zdjęcie zwykle ma drogę wzroku w głąb (oś hali, schody), więc postać jej nie zasłania. Dobrze działają kontrast skali (duża postać z przodu, mała w głębi) i mniejszy kontrast w oddali zamiast rozmycia. Najwyżej jeden mały dodatek. NIE: duży wycinek na tle, wtapianie rysunku w zdjęcie (np. postać za murkiem), naklejka z logo za postacią.
6. **Styl kanału (v69):** cała grafika w spójnym klimacie kanału (np. nocny granatowo-turkusowy klimat, miasto nocą za oknami biura), logo marki świeci w górnym rogu (tylko znana marka, pkt 8), twarz bohatera realistyczna, w kolorze, duża po prawej. Każda miniaturka w tym stylu; inny styl tylko na prośbę użytkownika albo przy znanej marce (pkt 10). Turkus nie na nazwie marki („this is my style, and next videos need to be in this style”).
7. **Napis: dwa paski (v69):** dwa lekko pochylone paski-etykiety jeden pod drugim przy lewym dolnym rogu, nie na twarzy: górny granatowy z turkusową ramką i białym grubym tekstem, dolny jasnoturkusowy z granatowym tekstem. Dwa krótkie zdania po 2–5 słów, wielkie litery, polskie znaki. Napis generuje generator obrazu (Codex albo rezerwa z W2) razem z obrazem, nie doklejamy go skryptem; każdą wersję sprawdzamy w powiększeniu litera po literze. Hasło chwytliwe, o tym, z czego bohater jest znany, zgodne z tytułem; czerwień tylko przy negatywnym haśle. Dlaczego: wersje z napisem w dwóch paskach generowanym razem z obrazem wyglądają spójniej niż napis doklejany skryptem.
8. **Logo marki (v54, v53, v16, v75):** tylko marki znanej w Polsce (np. Apple); nieznanej nie dajemy, wtedy miniaturka jest bez logo. Dlaczego: w poprzednim filmie nieznane logo marki musiało zniknąć z miniaturek. Logo w dzisiejszej postaci, nie historyczne, nawet gdy scena jest z tamtych lat (tęczowe logo Apple 1977–1998 widz skojarzy z LGBT; „każdy kojarzy Apple z białym logo”). Białe, od razu poprawne w generacji (v55): logo podmienione na gotowej ilustracji zepsuło spójność, więc generujemy od nowa. Logo zamiast słowa marki; oficjalne logo z Wikimedia Commons (v16).
9. **NIE (v69):** obwódka i poświata wokół postaci, szara albo grafitowa twarz, dzienne płaskie tło, turkus tylko w napisie, przemalowane, rozmyte albo zbliżone tło, czerwone kółka, napis z poświatą zamiast pasków.
10. **Znana marka albo gra z własną estetyką (v81, v82):** widz od pierwszego spojrzenia wie, o czym jest film.
   - **Domyślnie układ kanału w barwach i stylu marki:** miejsca elementów jak w pkt 6–7 (postać po prawej, logo w górnym rogu, dwa pochylone paski w lewym dolnym rogu), ale tło, kolory i paski marki, a zamiast twarzy twórców to, co widz zna: postacie, logo, miejsce.
   - Opcjonalnie wariant w pełnym stylu marki.
   - Dlaczego: przy znanej grze lub marce twarze twórców są nieznane widzom („100% viewers don't know the faces we are showing”).
11. **Kolejność czytania (v83):** napis, potem twarz, potem logo. Logo na tyle duże, żeby widz dostrzegł je jako trzecie, ale mniejsze i słabsze od napisu i twarzy („user reads the text, next he sees the face, and next he sees the logo… cognitive process of the human”).
12. **Ostrość (v83):** postać i tło ostre, bez miękkiego, rozmytego obrazu z generatora. Sprawdzamy w powiększeniu, w razie potrzeby wyostrzamy. Dlaczego: generator często daje zbyt miękki obraz, co widać dopiero w powiększeniu.

**3. Ocena użytkownika, razem z oceną filmu (v51):** klikana strona (lokalny serwer, wybór zapisuje się do `wybor.json`): tytuły do wyboru i od razu do poprawienia, opis do poprawienia (v75), miniaturki (mała jak na liście YouTube i duża) do zaznaczenia, pole uwag. **STOP** do akceptacji.
- **Wzór paczki (v75):** opis edytowalny (pole `opis` w `wybor.json`), `/wybory` zwraca domyślnie pierwszy tytuł paczki, gdy użytkownik go nie zmienił, ETag liczony z pliku, testy `test_*.py`. Do zestawu (W9) wpisuje go sesja narzędzi. Dlaczego: w poprzednim filmie opisu nie dało się poprawić, a rozszerzenie podglądu pokazywało „brak tytułu”.
- **Wybór miniaturek w trzech krokach (v57):** na stronie oceny użytkownik zaznacza dowolnie wiele miniaturek, przyciskiem „Otwórz na YouTube” ogląda je wśród prawdziwych filmów (rozszerzenie pokazuje wszystkie zaznaczone), wraca i zostawia 3 do testu A/B, potem mówi „gotowe”. Strona nie ogranicza zaznaczenia do 3.
- **Podgląd na YouTube (v53, v58, v75):** jedno rozszerzenie dla wszystkich filmów, w przeglądarce wczytana jedna kopia: `narzedzia/wideo/podglad-youtube`. „Otwórz na YouTube” sam przekazuje rozszerzeniu port strony oceny, bez ręcznego ustawiania (kod zmienia sesja narzędzi). Paczkę oddajemy dopiero, gdy podgląd działa z nowym filmem. Dlaczego (v75): w poprzednim filmie rozszerzenie wzięło zapisany port starszego filmu i pokazało stare miniaturki — przekazanie portu musi być automatyczne.

**4. Wrzucanie:** agent w Brave użytkownika (zalogowany na Twój kanał): plik, paczka, wybrane miniaturki (maks. 3 do testu), film od razu **zaplanowany** na termin z kalendarza (W1).
- **Duży plik bez przeciągania** (v16): `silnik/most_wideo.py PLIK 8798` wystawia plik na lokalnym serwerze, a strona Studio sama go pobiera i podstawia. Brave raz pyta o dostęp do localhost.
- **Test A/B (v69):** 3 miniaturki ustawione przy wrzucaniu (W1); po publikacji agent sprawdza w Studio, że test trwa. Zmiana zestawu = test od nowa. Dlaczego: w poprzednim filmie test nie ruszył.
- **„Wykorzystanie AI”: zawsze „Nie” (v59).** Agent zaznacza to pole sam. Dlaczego: w filmie są prawdziwe zdjęcia, klipy, cytaty i rysunki; lektor z generatora (np. Gemini TTS) to głos generyczny, nie klon znanej osoby, więc YouTube nie wymaga oznaczenia. Gdyby film miał klon głosu albo realistyczną scenę, której nie było – pytamy użytkownika.
- **„Płatna promocja”: zawsze „Nie, mój film nie zawiera płatnej promocji” (v84, v85).** Agent zaznacza to sam i nigdy o to nie pyta; „Tak” tylko, gdy użytkownik sam powie, że film ma płatną promocję. Dlaczego: w poprzednim filmie pole zostało puste i użytkownik zaznaczył je sam („if I didn't say anything, agent should assume that there is no paid promotion”).
- **Przeglądarka tylko u agenta przeglądarki (model: W2) (v62, v71).** Wrzucanie, planowanie, „Podobny film” i każde klikanie w Studio robi sesja agenta przeglądarki. Szef nigdy sam nie obsługuje przeglądarki: wyznacza terminy i wysyła mu zlecenie. Zgoda: jedno „tak” użytkownika na cały film, wpisane w sesji agenta (W1). Dlaczego: bez tej reguły szef potrafił sam przejmować planowanie w przeglądarce.
- Dlaczego wrzucanie przez przeglądarkę: użytkownik chce wrzucania automatycznego, bez konfiguracji („przez moją przeglądarkę, gdzie jestem zalogowany”); API YouTube blokuje filmy z niezweryfikowanego projektu jako prywatne.
- Później: przy wielu filmach wrzucanie zamieniamy na skrypt (skrypt przeglądarki).

**5. Sprawdzenie praw autorskich** w oknie wrzucania → raport. Problem → poprawka sceny (`odcinki.py`) i ponowne wrzucenie.

**6. Publikacja w zaplanowanym terminie (W1, v69).** Datę publikacji wpisujemy do `STAN.md`. **Zaraz potem wpis historii projektu** do vaulta (inbox, `YYYY-MM-DD-historia-<projekt>.md`, reguła w `vault/system/zasady-agentow.md`), z sekcją „Otwarte na następny film”. Zadania filmu z terminem do kalendarza (v77): patrz W10.
- **Planujemy przez „Zaplanuj”** (v16), bo daje ten sam zasięg co publikacja ręczna i nikt nie musi czekać przy komputerze. Termin filmu: W12 (v79); 16:30 jest przed wieczornym szczytem 18–22; po miesiącu sprawdzamy w Studio „Kiedy Twoi widzowie są na YouTube”. **Powiadomienia subskrybentów wyłączone** (odznaczone) dla filmów i shortów.

**7. Kalendarz publikacji (v61, v97):** zaraz po akceptacji shortów szef wyznacza im pierwsze wolne terminy z kalendarza, nie czekając na upublicznienie filmu (W1, terminy i wpisy: W12, v79, v95), a agent przeglądarki w Brave wrzuca je i planuje (v62; „Podobny film”: [[proces-shortow]], v86). Dlaczego: przy filmie dziennie shorty nie mogą się nakładać.

**Shorty** (liczba i zasady w [[proces-shortow]]): wybór momentów, montaż (STOP: akceptacja użytkownika), wrzucenie i zaplanowanie.

### Etap C, sprzątanie (krok zamykający, patrz W10; v75, v76, v78, v90)
- **Najpierw źródła do biblioteki (v76):** patrz W9. To krok procesu, bez pytania, bo nic nie znika.
- Pytanie do użytkownika (kiedy: patrz W10): „Posprzątać pliki po filmie X?”. Nigdy automatycznie. Stała zgoda z góry tego nie obejmuje.
- Po „tak” usuwamy pliki robocze (wycinki z nagrań, które są w bibliotece, klatki i rendery pośrednie, logi) oraz gotowy film i gotowe shorty (v78). Plik filmu albo shorta kasujemy dopiero, gdy jest na YouTube (publiczny albo zaplanowany). Łącza do biblioteki zostają; nigdy nie kasujemy rekurencyjnie przez łącze.
- Zostaje: lista źródeł i autorów (obrona przy zgłoszeniu praw autorskich), scenariusz, `STAN.md`, skrypty, nagrania lektora i użytkownika, paczka publikacji z miniaturkami; źródła w bibliotece (W9).
- **Wolne miejsce przed startem filmu (v75):** szef sprawdza wolne miejsce na dysku; gdy jest go mało, najpierw pyta o sprzątanie opublikowanych filmów.
- Dlaczego (v75, zamiast 30 dni z v7): przy trzech filmach naraz na dysku zostało 3,6 GB i produkcja miała stanąć, a opublikowane filmy trzymały 140 GB.
- Dlaczego (v78): film i shorty są na YouTube, więc kopia na dysku tylko zajmuje miejsce („I don't need the ready movie… because I have it on YouTube. And shorts the same”).

### Przegląd i wpis historii
- **Przegląd procesu po filmie (v24):** patrz W10. W filmie dodatkowo: czyje materiały weszły do filmu (Gemini, Codex, yt-dlp) i ile limitu zużyły kroki.
- **Ostatni krok: wpis historii (v31):** patrz W10.

## Historia zmian
