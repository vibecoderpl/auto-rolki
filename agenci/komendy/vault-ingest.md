---
description: Przetwórz inbox vaulta na strony wiki według vault/SCHEMA.md.
---

**Gdzie jest vault:** folder z `$VAULT_DIR` (np. `~/praca/vault`), poza każdym repo. Czytaj `vault/…` w tej komendzie i w `SCHEMA.md` jako ten folder. Tam, gdzie `SCHEMA.md` mówi o commicie, użyj backupu: `pwsh -NoProfile -File <repo>/agenci/backup/backup.ps1 -Opis "<opis>"`. Nigdy nie uruchamiaj gita w folderze vaulta.

Wykonaj workflow Ingest z `vault/SCHEMA.md` §3.1.

1. Przeczytaj `vault/SCHEMA.md`.
2. Najpierw backup z `-Opis "przed ingest"` (punkt przywracania).
3. Wylistuj `vault/system/inbox/`. Pusty → „inbox pusty, nie ma czego przetwarzać”.
4. Wykonaj §3.1 kroki 3–10: jedna tabela dla całego inboxu i jedno OK (osobne pytanie tylko, gdy plik zmienia istniejącą stronę), potem strona po stronie.
5. Na koniec auto-lint dotkniętych stron (§3.3).
6. Backup z `-Opis "ingest <N>: <slugi>"`.
