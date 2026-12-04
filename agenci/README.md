# Agenci: struktura pracy, vault i kalendarz

Tak pracuje autor auto-rolki: rozmawia z jedną sesją Claude Code („Boss”), a ta pilnuje sesji projektowych, zadań zaplanowanych i subagentów. Decyzje lądują w vaulcie Obsidian, daty w Kalendarzu Google.

## Ustawienie (raz)

1. Wybierz folder pracy, np. `~/praca`. Skopiuj do niego `agenci/vault` jako `~/praca/vault` i sklonuj obok repo.
2. W `~/praca/CLAUDE.md` wpisz jedną linię: `@vault/system/zasady-agentow.md`. W `~/.claude/CLAUDE.md`: `@<pełna ścieżka>/vault/system/zasady-ogolne.md`.
3. Ustaw zmienną `VAULT_DIR` na folder vaulta. Backup: `pwsh -NoProfile -File agenci/backup/backup.ps1 -Opis "co się zmieniło"` (lokalny git poza vaultem, nic nie wychodzi z dysku).
4. Komendy `/capture`, `/vault-ingest`, `/vault-lint`: skopiuj `agenci/komendy/*.md` do `~/praca/.claude/commands/`.
5. Hook lintu procesów: w `~/.claude/settings.json` dodaj zawartość `agenci/hook-proces-lint.json`.
6. Kalendarz: podłącz w Claude konektor Google Calendar. Załóż dwa kalendarze: „Claude – dla Ciebie” (Twoje zadania) i „Claude – techniczne” (zadania agentów i publikacje). Ich ID wpisz w `agenci/zadania/*/SKILL.md` w miejsca `<ID_…>`.
7. Zadania zaplanowane: skopiuj folder z `agenci/zadania/` do `~/.claude/scheduled-tasks/` i włącz je w aplikacji Claude (Zadania zaplanowane).
8. Boss: nazwij jedną sesję „Boss”. Jej id (`local_…`) wpisz w `vault/system/delegacja.md` i w zadaniach zamiast `<ID_SESJI_BOSSA>`.

## Co tu jest

| Plik | Po co |
|---|---|
| `vault/system/zasady-agentow.md` | zasady dla wszystkich sesji: vault, procesy wideo, Boss mode, sposób pracy |
| `vault/system/zasady-ogolne.md` | zasady dla każdej odpowiedzi (nie przytłaczaj itd.) |
| `vault/system/delegacja.md` | wpis „decyduj za mnie”: zakres, od, do |
| `vault/SCHEMA.md` | kontrakt vaulta: capture, ingest, lint, format stron |
| `komendy/` | `/capture`, `/vault-ingest`, `/vault-lint` |
| `backup/backup.ps1` | lokalna historia vaulta |
| `zadania/sync-kalendarz` | 2× dziennie kopia kalendarza do vaulta + kontrola publikacji |
| `zadania/wynik-testu-ab` | przykład zadania na datę: wynik testu miniaturek A/B |
