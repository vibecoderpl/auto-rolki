FORMAT WYNIKU (obowiązkowy). Odpowiedz WYŁĄCZNIE blokiem ```jsonl, jedna pozycja = jedna linia JSON, bez komentarzy poza blokiem. Pola:
{"okres":"<nr okresu>","typ":"fakt|zdjecie|wideo|wywiad|archiwum","opis":"<jedno zdanie po polsku: co to jest / co widać / co się stało>","data":"<RRRR-MM-DD albo RRRR-MM albo RRRR>","url":"<link, który faktycznie widziałeś>","t":"<dla wideo: moment w sekundach od początku, inaczej null>","cytat":"<dla wideo/wywiadu: dosłowne zdanie w języku oryginału, które pada w tym momencie, inaczej null>","autor":"<autor zdjęcia / kanał / wydawca, np. 'fot. Norman Seeff', 'Computer History Museum'>","zaskakuje":true|false,"wymiary":"<dla zdjęcia: szer x wys w px, jeśli widać, inaczej null>"}
Zasady:
- Nie wymyślaj URL-i ani cytatów. Podawaj tylko to, co widziałeś. Cytat musi paść dosłownie w podanym nagraniu.
- Bez filtra licencji (prawo cytatu): nie pomijaj materiału z powodu licencji, nie pisz, że „wymaga licencji”. Zawsze autor i źródło.
- Tylko prawdziwe zdjęcia i nagrania, nic generowanego.
- Z zapasem: im więcej dobrych pozycji, tym lepiej (cel: 25–50 pozycji na okres), w tym min. 8 wideo/wywiadów z momentem i cytatem.
- "zaskakuje": true przy rzeczach mało znanych.
- Nie uruchamiaj poleceń w terminalu, używaj tylko wyszukiwania w sieci. Nie loguj się, nie wypełniaj formularzy.
