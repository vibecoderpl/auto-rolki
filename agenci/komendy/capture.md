---
description: Wrzuć myśl do inboxu vaulta jako plik capture. Strony wiki aktualizuje dopiero /vault-ingest.
argument-hint: <tekst do zapisania>
---

**Gdzie jest vault:** folder z `$VAULT_DIR` (np. `~/praca/vault`), poza każdym repo. Czytaj `vault/…` w tej komendzie i w `SCHEMA.md` jako ten folder. Tam, gdzie `SCHEMA.md` mówi o commicie, użyj backupu: `pwsh -NoProfile -File <repo>/agenci/backup/backup.ps1 -Opis "<opis>"`. Nigdy nie uruchamiaj gita w folderze vaulta.

Wykonaj workflow Capture z `vault/SCHEMA.md` §3.2. Treść to argument komendy (albo tekst po „capture:” / „vault this:”).

1. Przeczytaj `vault/SCHEMA.md` §3.2.
2. Sam wybierz slug i session-context (§3.2 krok 2). Nie pytaj o potwierdzenie; pytaj tylko, gdy nie wiadomo, co zapisać.
3. Zapisz `vault/system/inbox/YYYY-MM-DD-<slug>.md` z frontmatter i blokiem verbatim z §3.2. Każda decyzja to nowy plik.
4. Dopisz wpis do `vault/log.md` (§8), typ `capture`, `wrote:` = nowy plik.
5. Backup z `-Opis "capture <slug>"`.
6. Podaj użytkownikowi ścieżkę i wróć do rozmowy.
