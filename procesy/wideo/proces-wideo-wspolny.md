---
title: Proces wideo – część wspólna (baza dla wszystkich formatów)
type: concept
status: active
version: w34
tags: [proces, wideo, youtube, codex, gemini, claude]
related:
  - "[[proces-filmow]]"
  - "[[proces-teledyskow]]"
  - "[[proces-shortow]]"
  - "[[proces-ai-balls]]"
  - "[[proces-robo-news]]"
---

# Proces wideo – część wspólna (w34)

Baza dla każdego formatu wideo: film dokumentalny ([[proces-filmow]]), teledysk ([[proces-teledyskow]]), shorty ([[proces-shortow]]), satyra AI-balls ([[proces-ai-balls]], na bazie shortów), newsy RoboNews ([[proces-robo-news]], na bazie filmów). Tu są tylko zasady, które dotyczą wszystkich formatów. Wszystko, co dotyczy jednego, jest w jego procesie.

## Jak czytać i jak zmieniać ten proces
- **Zmiany wprowadza subagent, nie szef (w16).** Szef zbiera decyzje użytkownika (W10) w jeden plik, uruchamia subagenta (model i effort: W2), a potem sprawdza wynik.
- **Czytanie:** najpierw ta strona, potem proces swojego formatu. Proces formatu ma **dodatki** (to, czego tu nie ma) i **wyjątki** („Zastępuje W4: …”). Wyjątek wygrywa, ale tylko w tym formacie.
- **Zmiana dla wszystkich formatów** → tylko tutaj, nowa wersja (w2, w3…) w „Historii zmian”, a w procesach formatów podnieś „Wymaga części wspólnej w…”.
- **Zmiana dla jednego formatu** → tylko w jego pliku, jako dodatek albo wyjątek z numerem W. Wyjątek bez numeru jest niedozwolony.
- **Nie kopiuj zdań między plikami.** Odwołuj się: „patrz W5”.
- Zasada z bazy przestała pasować jednemu formatowi → zostaje tu, a format dostaje wyjątek.
- Po edycji pliku procesu sam uruchamia się `narzedzia/wideo/proces-lint.py` (hook Claude Code): skopiowane zdania, wyjątki bez numeru, stara wersja bazy. Błąd poprawiasz od razu.
- Zapis do vaulta jak zawsze: `log.md` i backup (`vault/system/zasady-agentow.md`).

## W1. Zasady nadrzędne
- **Boss mode (w27):** gdy plik delegacji ma aktywny wpis, Boss mode (`vault/system/zasady-agentow.md`) ma pierwszeństwo przed każdym „zapytaj użytkownika” i „tak” użytkownika w procesach.
- **Stała zgoda:** na wszystko, co konieczne do ukończenia procesu (pobieranie, narzędzia, sesje kroków), zgoda jest z góry. **Pytamy tylko, gdy w grze są pieniądze.** Obowiązuje każdą sesję kroku bez przekazywania. Bez logowania, formularzy i obchodzenia CAPTCHA.
- **Publikacja tylko po „tak” użytkownika (w11, w13, w33).** „Tak” to akceptacja filmu i paczki. **Jedno „tak” na cały film**, wpisane przez użytkownika w sesji agenta przeglądarki, obejmuje wrzucenie, termin, test A/B i shorty. **Gotowe znaczy od razu zaplanowane (w33):** każdy zaakceptowany materiał (film, short, odcinek serii interaktywnej, AI-balls, każdy format) wrzucamy od razu na wszystkie jego platformy jako **zaplanowany** na jego slot z siatki (W12), a wydarzenie w kalendarzu dostaje „(zaplanowany)”; nigdy nie czeka na dysku na dzień publikacji ani jako prywatny „na później”. Slot dalej niż limit planowania platformy (TikTok ok. 10 dni, Facebook i Instagram ok. 29 dni): wrzucamy od razu tam, gdzie się da, a dla reszty dodajemy wydarzenie „Agent: wrzuć na <platforma>” z zadaniem zaplanowanym na dzień, w którym slot wchodzi w limit (W10). Film dostaje test A/B już przy wrzucaniu. Prywatny tylko, gdy sprawdzenie praw autorskich znajdzie problem. Dlaczego: w poprzednim filmie wrzucenie jako prywatny zablokowało test A/B („putting video to private was a process error”); gotowy materiał od razu planujemy na termin („If it's ready, go… upload it and plan the publication to the specific time.”).
- **Plików nie usuwamy bez pytania.**
- **Odstępstwo od procesu nie zatrzymuje pracy (w12).** Gdy coś idzie inaczej niż w procesie, pracujemy dalej, od razu mówimy użytkownikowi jednym zdaniem, co i dlaczego, i dopisujemy punkt do „Do omówienia po filmie” (jedna sekcja na końcu tego pliku, z oznaczeniem formatu). Procesu w trakcie filmu nie zmieniamy. Dlaczego: praca idzie dalej, ale użytkownik ma informację na bieżąco („should continue, but I should have the information about it in the meantime”).
- **Użytkownik w pętli tylko tam, gdzie podnosi jakość (w13, w16):** hook (render testowy, pierwszy przegląd) i cały film z paczką; timeline już bez niego (w16); w tych punktach daje uwagi i poprawiamy. Przy publikacji wystarcza jedno „tak”. Dlaczego: („I am needed when the hook is ready. And next I am needed when the full video is ready”).
- **Każda decyzja użytkownika od razu do `STAN.md` projektu.** Nowa sesja wie tylko to, co jest zapisane.
- **Powtórzony błąd naprawiamy automatyczną kontrolą (skryptem), a nie kolejnym zapisem zasady.** („NAPRAW ten problem systemowo”).

## W2. Podział pracy i modele
Szef uruchamia i sprawdza kroki, pisze strony dla użytkownika. Claude jak najmniej, bo najdroższy. **Ta tabela to jedyne miejsce z modelami** (procesy formatów ich nie powtarzają). „A albo B” w kolumnie „Używamy”: szef wybiera według limitów (niżej). Effort zawsze medium (wyjątek: zmiany procesu, w16). „Najlepszy” tylko z testu, z datą testu, bo wynik dotyczy tej wersji modelu; nowy model → test na tym samym zadaniu i nowy wpis. Używamy modelu z najlepszym stosunkiem ceny do jakości.

| Zadanie | Najlepszy (test) | Używamy | Dlaczego |
|---|---|---|---|
| Szef: decyzje, recenzja i uwagi do scenariusza, ocena jakości | Claude Opus 5.5 | Claude Opus 5.5, jeden na projekt | wygrał test uwag (emocje, ludzie) |
| Szkic scenariusza i hooka | Claude Sonnet 5.5 = Gemini 4 Hydrogen | Gemini 4 Hydrogen albo Claude Sonnet 5.5 z Antigravity | ta sama jakość, różne pule limitów |
| Research okresami | Gemini 4 Hydrogen ≈ GPT-6.2 Sol | Gemini 4 Hydrogen | najtańszy przy tej samej liczbie dobrych pozycji |
| Momenty z transkryptów | Gemini 4 Neon | Gemini 4 Hydrogen, najpierw test na jednym okresie | najtańszy; Neon przy problemach |
| Łączenie researchu, braki, dopasowania, kandydaci muzyki | niesprawdzone | Gemini 4 Hydrogen | wynik sprawdza skrypt |
| Odsłuch głosu i muzyki | niesprawdzone | Gemini 4 Hydrogen | Gemini słyszy |
| Pierwsza kontrola klatek | niesprawdzone | Gemini 4 Hydrogen | próba dobra na poprzednim filmie |
| Kod, skrypty, sceny rozdziałów, podmiana głosu, montaż shortów | niesprawdzone | GPT-6.2 Sol (Codex) | Gemini nie uruchamia skryptów (W4); test `gpt-6-luna` wstrzymany |
| Grafiki i miniaturki (W5) | niesprawdzone | Codex, rezerwa Gemini (w21) | rezerwa przy małym limicie Codexa (w poprzednim filmie wyczerpany przy miniaturkach) |
| Zmiany procesu („Jak zmieniać”) | — | Claude Opus 5.5, effort xhigh, subagent szefa | decyzja użytkownika (w16) |
| Zadanie Claude'a bez kontekstu szefa (np. mapa sytuacji) | niesprawdzone | Claude Sonnet 5.5 z puli Antigravity | osobny limit; działa przez `agy` |
| Zalogowana przeglądarka (wrzucanie, planowanie, Studio) | — | Claude Haiku 5.5 | tylko Claude ma przeglądarkę użytkownika |
| Pobieranie, pomiary, sprawdzanie, render | — | skrypty (W9) | bez modelu |

- **Pętla:** tani model pisze, skrypt sprawdza, model poprawia, aż przejdzie. Szef ogląda tylko wynik albo oznaczone miejsca.
- **Test outsourcingu:** nowe zadanie dla tańszego modelu najpierw na próbę, na jednym kawałku. Kopia stanu sprzed zmiany, porównanie z wersją Claude'a. Psuje jakość → krok wraca do Claude'a.
- **Modele nie są na stałe:** nazwy to stan na dzień testu („jak wyjdą nowsze, to to zmienimy”, „nie tworzymy twardych zasad, tylko bardziej takie reguły”).
- **Koszty:** obniżamy koszt bez straty jakości, a jeśli strata jest nie do uniknięcia, to jak najmniejsza.
- **Claude jak najmniej (w3):** pracę rozkładamy równomiernie na Codexa i Gemini, żeby żaden nie wyczerpał się przed swoimi krokami stałymi.
- **Etykieta kroku (w3)** w procesie formatu: **stały** (tylko ten model: umie tylko on albo decyduje o jakości), **wymienny** (dowolny model, bo wynik sprawdza skrypt), **obojętny** (robi ten, kto ma limit).
- **Limity (w3).** Na starcie projektu, **przed pierwszym uruchomieniem jakiegokolwiek modelu (w6, także taniego Gemini)**, szef pyta użytkownika krótko: ile resetów zostało (Claude, Codex; Gemini resetów nie ma), czy daty odnowień tygodniowych się nie przesunęły, co w tym tygodniu oszczędzać. W tym samym pytaniu, przy zadaniu z minionym albo dzisiejszym terminem w „Zadaniach po publikacji” (W10): „To zadanie nie jest skończone: <zadanie>. Robimy je teraz czy po filmie?” (w22). Na tej podstawie ustala domyślny podział (przy „A albo B” w tabeli bierze model z puli, której zostało więcej; w Antigravity Gemini i „Claude and GPT” to osobne pule), a w trakcie zmienia go na słowo użytkownika („więcej Gemini”) i zapisuje w `STAN.md`. Codexa wolno wyczerpać, bo są resety: najpierw kroki wymienne przechodzą na Gemini, reset dopiero, gdy brak limitu blokuje krok stały. Daty odnowień tygodniowych (co 7 dni, rzadko się przesuwają — sprawdź własne w panelach kont, np. Claude niedziela 23:00, Gemini w Antigravity sobota ok. 20:00, Codex poniedziałek ok. 19:00). Dlaczego w6: w poprzednim filmie szef uruchomił Gemini Neon przed pytaniem o limity („dostosować dynamicznie model w zależności od limitów”).
- **Effort zawsze medium (w7).** Szef ustawia go w briefie każdego kroku, nie worker. Jedyny wyjątek: zmiany procesu na xhigh (tabela, w16). Low i high nie używamy: nieudany przebieg na low trzeba powtórzyć, więc wychodzi drożej. Oszczędzamy wyborem modelu: tańszy model do pracy mechanicznej (np. Codex `gpt-6-luna` do pobierania, pomiarów, łączenia plików), najpierw test na jednym kawałku (wyżej). Dlaczego: w poprzednim filmie Codex dwa razy w jedną noc wyczerpał limit 5 h (scenariusze na high, duże zadania GPU).
- **Pula „Claude and GPT” w Antigravity (w9):** `narzedzia/wideo/agy-run.sh <folder> claude-sonnet-5-5-medium` (jest też `claude-opus-5-5-medium`) działa bez okna, na osobnym limicie (scenariusz testowy w ok. 1 min). Szef zostaje w Claude Code, bo musi znać cały projekt.

## W3. Sesje, briefy, raporty
- Szef sam uruchamia workerów (z modelem i effort), żeby ich raport go obudził. Briefu nie wysyła do sesji, którą użytkownik otworzył w terminalu: raport może nie dojść. Zaraz po briefie szef pilnuje plików wyniku (Monitor, ostrzeżenie po 15 min bez postępu), a po restarcie swojej sesji najpierw czyta `postep.md`. Dlaczego: w poprzednich filmach worker skończył bez powiadomienia i stał bezczynnie (ok. 1 h 45 min). Nowa sesja tylko dla dużego kroku. Drobne poprawki idą do istniejącej sesji kroku. Szef pisze mało i rzadko.
- **Sesje kroków tylko w turze użytkownika (w16).** Osobną sesję kroku szef startuje, gdy odpowiada na wiadomość użytkownika. Gdy budzi się sam (zdarzenie automatyczne: raport, monitor), aplikacja odmawia startu sesji; wtedy krok robi subagent w sesji szefa, w tle (model: W2), a nie przechodzi do innego modelu. Dlaczego: w poprzednich filmach krok przez to poszedł do Codexa.
- Sesje kroków nie pytają użytkownika (zakaz AskUserQuestion, bo okienko blokuje sesję). Pytają szefa, a ten odpowiada w granicach `STAN.md` i stałej zgody.
- **Brief zawsze wskazuje oba pliki procesu** (tę stronę i proces formatu) albo zawiera ich potrzebne fragmenty. Gemini i Codex nie czytają `CLAUDE.md`.
- Długie zadania idą w tle, bez sprawdzania co chwilę.

## W4. Gemini przez Antigravity CLI (`agy`)
- Przez wrapper `narzedzia/wideo/agy-run.sh <folder> <model> [prompt] [wynik]`, który ponawia przy „empty conversation id”. Pod spodem: `agy -p … --model … --print-timeout 20m`, bez `--sandbox` (subskrypcja użytkownika). Każde uruchomienie we własnym folderze, starty po kolei z kilkusekundowym odstępem, bo dwa naraz się psują.
- Gemini zapisuje pliki tylko w folderze roboczym (reguła allow, ustawia sesja narzędzi; w21), ale nie uruchamia skryptów, które coś zapisują. Skrypty uruchamia szef albo skrypt etapu. Dlaczego w21: `agy` bez okna odmówił `write_file`.
- Gemini myli drobiazgi (czasy, długości, daty, martwe linki). Wszystko, co podaje, sprawdza skrypt.
- Czasy z audio od Gemini są niewiarygodne. Tekst bierzemy od Gemini, czasy ze skryptu (Whisper, energia głosu).
- Dużo audio naraz kończy się timeoutem 20 min. Audio dajemy porcjami.

## W5. Grafiki z Codexa
- **Kilka workerów naraz**, każdy z własnym, nowym wątkiem (wspólny wątek miesza obrazy, a przejęty jest zajęty). Te same referencje stylu i bohatera przy każdym obrazie. O tym, czy obraz jest gotowy, decyduje plik obrazu, nie rezerwacja. Po awarii czyścimy rezerwacje brakujących obrazów. Worker dostaje czystą listę nazw. Po tych poprawkach: 4 obrazy co ok. minutę. Skrypty: `narzedzia/wideo/obrazy/` (`worker.sh`, `codex-obraz-par.sh`).
- **Limit:** ok. 25 obrazów na sesję, odnawia się po ok. 3 h, wspólny dla konta.

## W6. Obraz reaguje na dźwięk
Analiza audio: bity, dropy, początki zdań. Każde mocne uderzenie widać na ekranie (zmiana sceny albo efekt), słabsze małym efektem. Kontrola po renderze.

## W7. Render i kontrola
- **GPU domyślnie.** Kodowanie sprzętowe GPU (np. `h264_amf` / `hevc_amf` na AMD; dobierz enkoder do swojej karty). Liczenie klatek na GPU tam, gdzie silnik to ma (moderngl, przełącznik `FILM_GPU`). Przed renderem sprawdź, czy GPU pracuje. Render bez GPU to błąd procesu. Dlaczego: render testowy poprzedniego filmu (3,6 min) liczył się ok. 30 min na samym CPU („GPU ma być domyślnie używane”).
- **GPU obciążone, nie tylko włączone (w5, w10).** Silnik liczy całą klatkę na GPU i koduje bez kopiowania (DX11 → AMF); po przebudowie ok. 144 klatek/s zamiast 44, jakość bez zmian (PSNR ≥ 49,9 dB). Log renderu kończy linia `RENDER PODSUMOWANIE` (ile klatek GPU, ile CPU; przy powrocie na CPU: która scena i dlaczego). Dlaczego: w poprzednim filmie render szedł z `FILM_GPU=1`, a karta miała 1–3% („karta graficzna nie jest tak naprawdę używana”).
- **Render pilnowany:** monitor zgłasza zastój logu powyżej 5 min i błąd. Dlaczego: w poprzednim filmie jeden proces renderu padł, a reszta czekała 37 min bez sygnału.
- **Po renderze kontrola automatyczna:** liczby (jasność, czarne klatki, powtórki obrazów) i klatki. Tani Gemini oznacza podejrzane miejsca, szef ogląda oznaczone i wyrywkowo resztę.

## W8. Strony dla użytkownika
- Ocena na klikanej stronie (oś czasu, wybory). Uwagi zapisują się od razu do pliku, agent je wprowadza. Stronę otwieramy w przeglądarce użytkownika i podajemy pełną ścieżkę albo adres.
- Do ogarnięcia jednym spojrzeniem: krótkie etykiety, bez zdań wyjaśnień.

## W9. Zestaw skryptów
Gotowe skrypty zamiast pisania od zera: `narzedzia/wideo/` (README w środku, m.in. `agy-run.sh`, `proces-lint.py`). Brakujący skrypt agent dopisuje i od razu dokłada do zestawu. Spis narzędzi z kartami w `vault/`; nowe narzędzie dostaje kartę z wersjami.
- **Nagrywarka lektora jest jedna dla wszystkich filmów (w15).** Nagrania każdy film trzyma w swoim folderze, więc się nie nadpisują. Domyślny port 8814 zajmuje jeden film naraz: gdy jest zajęty, uruchom swoją z `--port N` (np. 8815, 8816), nigdy nie zamykaj cudzej, bo użytkownik może właśnie nagrywać. Kod nagrywarki (`narzedzia/wideo/nagrywarka-lektor/`) zmienia tylko sesja nagrywarki, sesja filmu zgłasza potrzebę użytkownikowi. Dlaczego: przy kilku filmach naraz sesja filmu zmieniła wspólny `serwer.py`, a użytkownik jest lektorem w każdym filmie.
- **Wspólna biblioteka materiałów (w17):** folder `biblioteka-materialow/` (podfolder na film) z indeksem `indeks.jsonl`, skrypt `narzedzia/wideo/materialy/biblioteka.py`.
  - **Przed pobraniem** nagrania albo zdjęcia sprawdzamy bibliotekę (`biblioteka.py url <adres>`, `szukaj <fraza>`). Pobieramy tylko braki.
  - **Po publikacji** źródła filmu (nagrania w najlepszej pobranej jakości, zdjęcia, podglądy, stykówki, transkrypty, lista momentów) przenosimy do biblioteki, w folderze filmu zostaje łącze, a wpisy idą do indeksu (`dodaj`). Autor i źródło zawsze w indeksie.
  - **Sprzątanie kasuje tylko pliki robocze.** Źródeł nie kasujemy.
  - **Otwarte: dysk.** Dysk zewnętrzny na bibliotekę (2 TB, ok. 300–400 zł) to wydatek, więc decyduje użytkownik (W1).
  - Dlaczego: przy wielu filmach YouTube blokuje pobieranie, a kolejne filmy o podobnej tematyce powtarzają dużą część materiału (w przykładowym filmie źródła ok. 5 GB, pliki robocze ok. 24 GB).

## W10. Po projekcie
- **Kolejność (w24):** przegląd, wpis historii, zadania po publikacji, sprzątanie, zgłoszenie końca. Sprzątanie zamyka projekt: szef sam proponuje je z listą „usuwamy / zostaje”, robi po „tak” (zaplanowany na YouTube = już na YouTube) i dopiero wtedy zgłasza koniec; sesję archiwizuje użytkownik. Dlaczego: w poprzednim filmie szef zgłosił „skończone” bez propozycji sprzątania.
- **Przegląd procesu (w12, w14):** po każdym filmie szef pokazuje wszystkie punkty z „Do omówienia po filmie” naraz, każdy z rekomendacją, i dorzuca, co nie wyszło. Użytkownik odpowiada w jednej wiadomości: robimy (→ nowa wersja według „Jak zmieniać”), zostaje albo skreślamy (→ historia zmian).
- **Wpis historii** do vaulta (reguła w `vault/system/zasady-agentow.md`, „Historia projektów”).
- **Zadania po publikacji (w18, w31, w32):** wydarzenia w kalendarzach Google (W12): zadanie użytkownika w „Claude – dla Ciebie”, zadanie agenta w „Claude – techniczne”. Kopia: `vault/system/kalendarz-google-backup.md`.
  - **Przy publikacji** szef dodaje zadania filmu z terminem, np. wynik testu A/B miniaturek ok. 14 dni po upublicznieniu.
  - **Kto:** domyślnie „agent”. „Użytkownik” tylko przy tym, co może zrobić tylko on (lista w W12, w31), np. sprzątanie plików po filmie i to, co zawsze wymaga zgody (pieniądze, kasowanie; W1). **„agent, po zgodzie użytkownika” (w21):** agent mówi użytkownikowi, że zadanie czeka na jego decyzję, po „tak” zleca je agentowi przeglądarki i podaje wynik („it needs my decision. And I would agree and he would do it”).
  - **Status** w opisie wydarzenia: „do zrobienia” albo „zrobione DD.MM: wynik w jednym zdaniu”; w wydarzeniu agenta z dopiskiem „[zadanie `id`]” (niżej).
  - **Zadanie agenta z terminem dostaje zadanie zaplanowane (w30).** Sesja, która dodaje wydarzenie agenta z terminem, od razu tworzy jednorazowe zadanie zaplanowane Claude'a (`mcp__scheduled-tasks__create_scheduled_task`) na ten termin, a jego `taskId` wpisuje w opisie wydarzenia jako „[zadanie `id`]”. W terminie zadanie robi swoje, aktualizuje wydarzenie i wysyła Bossowi (id w pliku delegacji) jedną linię przez `mcp__ccd_session_mgmt__send_message` (SendMessage w zadaniach zaplanowanych nie działa). Prace maszyn odzywają się tylko przy błędzie albo z wynikiem. Dlaczego: wiersz w tabeli nikogo nie budzi.
  - **Kontrola szefa zostaje zabezpieczeniem (w30).** Obejmuje wydarzenia agenta otwarte po terminie, gdy ich zadanie zaplanowane już się wykonało albo go nie ma. Zadania, które jeszcze czeka (`list_scheduled_tasks`: `nextRunAt`, `waiting`), szef nie wyręcza, żeby nic nie poszło dwa razy. **Na starcie projektu** szef pyta o zaległe zadania razem z limitami (W2) i robi je od razu albo po filmie, według odpowiedzi (w22). **Po skończeniu filmu, przy wpisie historii,** szef czyta oba kalendarze. Zadania „agent” z minionym terminem robi sam i odhacza z wynikiem; to, co dzieje się w Studio, zleca agentowi przeglądarki (W2). Przy zadaniach „użytkownik” zadaje jedno krótkie pytanie.
  - Wniosek z testu A/B, który zmienia proces, idzie do „Do omówienia po filmie”.
  - Dlaczego: po każdym filmie sesja jest archiwizowana, a nowy film zaczyna świeży agent, więc zadania z terminem w przyszłości giną (były tylko w pamięci Claude'a).

## W11. Dźwięk jak w „Arcane” (w4)
Wzór: serial „Arcane” (Riot Games, Fortiche). Muzykę i dźwięk robiono od pierwszego szkicu obrazu, a nie doklejano na końcu („chcę top of the top dźwięk… my nie jesteśmy gorsi”).
- **Jeden plan czasów.** Najpierw szkic czasów (kiedy co się dzieje), potem dźwięk pod te momenty, na końcu obraz dopasowany do gotowego dźwięku. Dźwięk widoczny na ekranie (klawisz, instrument, śpiew) zawsze powstaje przed obrazem.
- **Plan dźwięku na timelinie:** przy każdej scenie widać, co prowadzi (głos, muzyka, efekt, cisza). Użytkownik ocenia dźwięk razem z timeline'em, nie dopiero po renderze.
- **Tło i efekty (detale):** pod zdjęciami i mapami tło miejsca (sala, ulica, biuro, tłum); co widać, to słychać (flesz, oklaski, klawiatura). **Najpierw prawdziwe nagrania** z bibliotek, które pozwalają na użytek komercyjny (np. CC0, YouTube Audio Library), z zapisanym autorem i źródłem; dobiera i sprawdza odsłuch Gemini. ElevenLabs tylko wtedy, gdy nic nie pasuje (płatny plan, więc zgoda użytkownika, W1). Podpis dźwiękowy kanału robimy sami, nie z internetu.
- **Muzyka cięta pod obraz,** nie jeden podkład w pętli: zmiana przy nowym rozdziale, uderzenie przy odkryciu, celowa cisza przed ważnym zdaniem.
- **Wspólny folder muzyki (w16):** folder `muzyka/` z listą utworów (autor, licencja, źródło, nastrój). Nowy projekt najpierw szuka w nim, a każdy dokłada tam swoją muzykę. Folder zakłada sesja narzędzi. Dlaczego: każda sesja pobierała muzykę od nowa.
- **Przekazywanie pałeczki:** w każdej chwili prowadzi jeden dźwięk, reszta się cofa. Głośność według planu, nie jeden stały poziom.
- **Podpis dźwiękowy kanału** ten sam w każdym filmie i shorcie (plansza Twojego kanału, `narzedzia/wideo/plansza/`).
- **Kontrola:** skrypt sprawdza, czy każde zdarzenie z planu ma dźwięk w tej samej klatce; Gemini słucha całości jak realizator (czasy od Gemini sprawdza skrypt, W4).
- Wchodzi od następnego projektu. **Na później:** muzyka generowana pod obraz (dziś za droga); wracamy, gdy koszt spadnie albo będzie budżet.

## W12. Kalendarz publikacji i siatka godzin (w19, w20, w25, w26, w28, w31, w32, w34)
- **Jeden kalendarz** dla filmów, shortów i odcinków serii interaktywnych (w31): Google Calendar, źródło prawdy dla dat (wyjątek od „Vault jest źródłem prawdy” w `vault/system/zasady-agentow.md`). Szef, czyli sesja, która publikuje, wpisuje termin publikacji w „Claude – techniczne” **przed** wrzuceniem, z „(plan)” w tytule. Zaraz po publikacji albo zaplanowaniu materiału wpisuje też następny termin i zadania użytkownika z godziną (w25).
- **Dwa kalendarze Google na koncie użytkownika (w31).** Agenci piszą tylko do nich:
  - **„Claude – dla Ciebie”** (pomarańczowy): tylko zadania użytkownika, czyli to, co może zrobić tylko on (nagrać, wybrać, zaakceptować, zalogować się, zapłacić).
  - **„Claude – techniczne”** (szary): publikacje i zadania agentów (W10). Użytkownik go odznacza i nie widzi.
  - **Prywatnych wydarzeń użytkownika** nigdy nie zmieniamy, nie przesuwamy ani nie usuwamy.
  - **Kopia w vaulcie:** `vault/system/kalendarz-google-backup.md`, eksport z Google o 6:00 i 15:00 (zadanie zaplanowane `sync-owner-calendar`, w Google tylko czyta; w32).
- **Kalendarz to część kroku publikacji (w32).** Kto planuje albo publikuje (sesja robocza, Boss albo jego subagent), ten sam aktualizuje wydarzenie, jako ostatnią czynność przed raportem. Sesji kalendarza tego nie zlecamy: przekazanie do innej sesji to słabe miejsce, bo wiadomość czeka w kolejce i nikogo nie budzi.
  - **Tytuł wydarzenia publikacji:** „(plan)” = termin ustalony, jeszcze nie wrzucone; „(zaplanowany)” = zaplanowane albo opublikowane na platformach. Trzeciego stanu nie dodajemy. Wydarzenia „Agent: …” znacznika nie mają: status w opisie, aktualizuje go samo zadanie (W10).
  - **Opis:** ID albo link z każdej platformy. Linii `vault-sync:` nie ruszamy.
  - **Brief** każdego planowania i publikacji ma ten krok jako stałą linię.
  - **Bramka:** raport planowania albo publikacji bez linii „kalendarz: <eventId> zaktualizowany” nie jest przyjęty. Sprawdza to szef projektu, a w Boss mode Boss („Akceptacja” w `vault/system/zasady-agentow.md`).
  - **Siatka bezpieczeństwa:** przy eksporcie `sync-owner-calendar` wysyła Bossowi jedną linię z publikacjami, które zaczynają się w ciągu 36 h albo już się zaczęły, a w tytule mają „(plan)” albo nie mają znacznika.
  - Dlaczego: w poprzednich publikacjach zaplanowane materiały dalej miały w kalendarzu „(plan)” i żadnych ID, bo brief agenta przeglądarki nie miał kroku kalendarza („it has to be like the part of the process, so I don't have to remind or check it about this matter”).
- **Plan i zadania użytkownika (w25, w31):** kalendarz trzyma też najbliższe terminy jeszcze bez wrzucenia (z „(plan)” w tytule, w „Claude – techniczne”) i zadania użytkownika z godziną (w „Claude – dla Ciebie”, np. „wybierz wynik odcinka N”, „obejrzyj MP4”; status „do zrobienia” albo „zrobione”). Na pytanie „co mam dziś zrobić?” szef czyta dzisiejsze wydarzenia „Claude – dla Ciebie” i podaje listę z godzinami. Dlaczego: wcześniej szef nie wiedział, kiedy idzie następny odcinek, bo w kalendarzu były tylko publikacje, które już wyszły („we have to keep in the calendar the things we need to do”).
- **Platformy:** YouTube (Twój kanał), TikTok, Facebook i Instagram (strona Twojej marki; jedna rolka w Meta Business Suite idzie na obie). Nigdy prywatny profil użytkownika.
  - **Gdzie co (w34):** shorty z filmów tylko YouTube (z „Podobny film”); odcinki serii interaktywnych i shorty AI-balls na wszystkie 4 platformy.
- **Meta bez użytkownika (w28):** plik do „Utwórz rolkę” wrzuca agent przeglądarki: łatka `HTMLInputElement.prototype.click` + `file_upload` (Claude in Chrome) do pola pliku, bez przeciągania. Dwie nieudane próby → zgłoś Bossowi (Boss mode, `vault/system/zasady-agentow.md`), nie użytkownikowi.
  - Godzinę wpisuj osobno: godzina, Tab, minuty (Europe/Vienna = czas polski). Link FB: `facebook.com/reel/<Identyfikator z „Szczegóły posta”>`; link IG jest dopiero po publikacji.
- **Przy planowaniu nigdy „Opublikuj teraz” (w28).** TikTok przy „Zaplanuj” w trakcie kontroli pokazuje „Kontynuować publikowanie?”: „Anuluj”, wyłącz „Kontrola treści lite” dla tego posta, znowu „Zaplanuj”.
- **Film:** 16:30, YouTube.
- **Siatka godzin (w31):** okno publikacji 7:00–19:00, sloty co 2 h: 7:00 seria 1 · 9:00 seria 2 · 11:00 short · 13:00 short (AI-balls) · 15:00 short · 17:00 seria 2 · 19:00 seria 1. Między kolejnymi shortami (wszystkie formaty, z odcinkami serii interaktywnych i AI-balls) 2–3 h, więc więcej niż 7 postów dziennie nie wchodzi. Dlaczego: („the publication range is from the 7 to 19… I would like the 2 or 3 hour break every short.”).
- **Shorty z filmów:** 11:00 albo 15:00 (13:00, gdy wolne), short bierze pierwszy wolny slot; shorty jednego filmu po jednym dziennie, od dnia po filmie.
- **Odcinki serii interaktywnych:** na TikToku, YouTube Shorts, Facebooku i Instagramie, 2 dziennie na serię. Każda seria ma własne 2 stałe godziny z siatki, które nie nakładają się na inne serie ani na shorty (w25): seria 1 — 7:00 i 19:00, seria 2 — 9:00 i 17:00 („we should move the hours so they dont overlap”).
- **Nigdy dwie publikacje w jednym terminie na tej samej platformie.** Dziennego limitu publikacji na YouTube nie ma (w20). Dlaczego: 2 odcinki serii dziennie i shorty filmów przekroczyłyby 3 na dobę („Let's not put a limit on the YouTube. Let's remove this 3 post a day limit”).
- Dlaczego: („The publication calendar for both long and short videos. Maybe this should be the united part of the processes”).

## Do omówienia po filmie
Odstępstwa, problemy i pomysły, także użytkownika (W1, W10). Wpis: **[format] co → propozycja**.

## Historia zmian
Historia zmian prowadzisz tutaj (nowa wersja na górze).
