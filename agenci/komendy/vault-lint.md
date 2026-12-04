---
description: Pełna kontrola zdrowia vaulta według vault/SCHEMA.md §3.3.
---

**Gdzie jest vault:** folder z `$VAULT_DIR` (np. `~/praca/vault`), poza każdym repo. Czytaj `vault/…` w tej komendzie i w `SCHEMA.md` jako ten folder. Tam, gdzie `SCHEMA.md` mówi o commicie, użyj backupu: `pwsh -NoProfile -File <repo>/agenci/backup/backup.ps1 -Opis "<opis>"`. Nigdy nie uruchamiaj gita w folderze vaulta.

Wykonaj Lint z `vault/SCHEMA.md` §3.3 na całym vaulcie.

1. Przeczytaj `vault/SCHEMA.md`.
2. Uruchom wszystkie 7 kontroli (sieroty, zepsute wikilinki, frontmatter, nieaktualne, powtórzone slugi, sprzeczności, pokrycie indeksu) na `vault/personal/**/*.md` i `vault/business/**/*.md`.
3. Wynik do `vault/.lint-report.md` (nadpisywany).
4. W czacie: dla każdej kontroli lista stron z powodem w jednej linii.
5. Zaproponuj bezpieczne poprawki, ale ich nie stosuj.

Ta komenda nie robi backupu i nie edytuje stron.
