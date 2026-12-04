---
name: wynik-testu-ab
description: Przykład zadania na datę: odczytaj wynik testu miniaturek A/B w YouTube Studio i zgłoś Bossowi
---

Zaplanowana kontrola kanału. Krótko. Bez płatnych usług. Nigdy git w vaulcie.

1. W przeglądarce użytkownika (Claude in Chrome) subagent przeglądarki czyta, TYLKO ODCZYT, wyniki testu miniaturek A/B w YouTube Studio dla filmu <link do filmu> (miniaturki <K1/K2/K3>). Niczego nie zmienia. Bez logowania; gdy wylogowany, zgłasza to.
2. Zapisz wynik w Kalendarzu Google: kalendarz „Claude – techniczne” (<ID_KALENDARZA_TECHNICZNE>), wydarzenie <EVENT_ID>: get_event, potem update_event z notificationLevel NONE, zmieniając TYLKO opis: pierwsza linia „zrobione DD.MM: <zwycięzca, udział>”, istniejące linie „[zadanie …]” i „vault-sync:” zostają niżej. Nie zmieniaj daty, godziny ani tytułu i nie dotykaj innych wydarzeń.
3. Test dalej trwa? Zostaw status „do zrobienia” i przesuń to zadanie o 2 dni (`update_scheduled_task`, fireAt) oraz jego wydarzenie w kalendarzu na ten sam termin.
4. Wyślij JEDNĄ linię z wynikiem do Bossa (`mcp__ccd_session_mgmt__send_message`, session_id `<ID_SESJI_BOSSA>`). Gdy wynik sugeruje zmianę procesu, napisz to. Gdy wysyłka się nie uda: PushNotification.
