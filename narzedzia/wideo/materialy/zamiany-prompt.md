Film dokumentalny o {bohater_miejscownik}. Zdjęcia ze znakiem wodnym (Getty itp.) są zakazane. W tym folderze:
- sceny-ze-znakiem.json: sceny, w których mat lub alt ma znak wodny (pole tekst = zdanie lektora),
- pula.json: pobranych zdjęć bez znaku wodnego (id, okres, opis, data, autor, wymiary, jakosc, uzyte_w_filmie).

Zadanie: dla każdej sceny zastąp każde zdjęcie ze znakiem wodnym (mat_znak_wodny / alt_znak_wodny = true) zdjęciem z puli.
Zasady:
- Zdjęcie musi pasować do zdania lektora: ta sama osoba, rzecz albo miejsce, i ten sam czas (nigdy zdjęcie wyraźnie późniejsze niż zdarzenie w zdaniu).
- Wybieraj najpierw z tego samego okresu. Lepsza jakosc (dobre > ok > słabe). Unikaj zdjęć, które już są w filmie (uzyte_w_filmie = true), chyba że nic innego nie pasuje.
- Gdy nic z puli nie pasuje, wpisz "ilustracja" i krótki opis ilustracji w stylu rysunkowym (jedno zdanie).
Zapisz plik zamiany.json: [{"nr":"003","mat":"<id albo ilustracja>","alt":"<id albo ilustracja albo null>","opis_ilustracji":"<gdy ilustracja>","powod":"<krótko>"}]. Sceny, w których zdjęcie bez znaku zostaje, przepisz z jego id bez zmian. Odpowiedz jednym zdaniem po zapisaniu.
