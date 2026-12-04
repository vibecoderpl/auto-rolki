# auto-rolki

Rolki (shorty, TikToki, Reelsy) z klocków. Każdy klocek wymienisz na swój.

## Start: skopiuj i wklej

1. Zainstaluj [Claude Code](https://claude.com/claude-code) (albo inny agent: Codex, Gemini CLI).
2. Otwórz go w pustym folderze i wklej:

```
Sklonuj gałąź wydanie z https://github.com/vibecoderpl/auto-rolki do podfolderu auto-rolki, wejdź do niego, przeczytaj AGENTS.md i zrób dokładnie to, co tam jest. Pytaj mnie tylko wtedy, gdy AGENTS.md każe.
```

3. Agent zapyta Cię **raz** o zgodę na wszystko, co zrobi. Odpowiedz „tak”. Dalej robi sam: instaluje, robi pierwszą rolkę i, jeśli chcesz, sam ulepsza to narzędzie przez PR-y.

Claude Code może jeszcze pytać o zgodę na pojedyncze polecenia. Wybierz wtedy „Yes, and don't ask again”.

Bez kluczy i bez płatnych usług. Konto GitHub jest potrzebne tylko do ulepszania.

## Jak to działa

```mermaid
flowchart LR
  T[temat.json] --> R[research]
  R -->|research.json| S[scenariusz]
  S -->|scenariusz.json| O[obrazy]
  S --> G[głos]
  O -->|obrazy/*.png| M[montaż]
  G -->|glos/*.wav + czasy słów| M
  M -->|rolka.mp4| K{kontrola}
  K -->|OK| P[publikacja]
  K -->|błąd| X[popraw i jeszcze raz]
  P --> W[wynik/: mp4 + opis]

  CFG[(config + profil)] -.wybiera klocki.-> R & S & O & G & M & K & P
```

| Klocek | Darmowy, w repo | Wymień na swój |
|---|---|---|
| research | fakty z `temat.json` | wyszukiwarka, LLM |
| scenariusz | gotowy plik albo scena na fakt | Twój agent pisze `scenariusz.json` |
| obrazy | karty generowane w Pillow | generator obrazów, zdjęcia |
| głos | ton (próbka) albo głos systemu | ElevenLabs, własne nagranie |
| montaż | ruch kamery + napisy, ffmpeg | swój silnik |
| kontrola | długość, tempo, napisy, głośność | własne reguły |
| publikacja | eksport do folderu; agent wrzuca po Twoim „tak” (AGENTS.md 3a) | skrypt wrzucania |

Klocek to plik `harness/blocks/<etap>/<nazwa>.py` z funkcją `run(ctx)` albo dowolny program (`cmd:...` w configu). Zasady: [`docs/klocki.md`](docs/klocki.md).

## Ręcznie

```bash
pip install -r requirements.txt        # do tego ffmpeg w PATH
python -m harness doctor
python -m harness run probka           # -> praca/probka/wynik/
```

## Pełny zestaw autora

Prosta ścieżka wyżej działa za darmo. Jakość autora daje jego cały proces i narzędzia:

| Folder | Co jest w środku |
|---|---|
| [`procesy/`](procesy/) | procesy jako instrukcje dla agentów (film, shorty, teledysk). Tu każdy dorzuca swój proces |
| [`narzedzia/`](narzedzia/) | kod: research, materiały, obrazy z Codexa, nagrywarka lektora, silnik renderu, kontrole, podgląd YouTube, paczka publikacji |
| [`agenci/`](agenci/) | struktura agentów (Boss + sesje), szablon vaulta Obsidian, kalendarz Google, zadania zaplanowane |

Potrzebne: Claude Code, Codex (obrazy), Antigravity CLI (Gemini), ElevenLabs (opcjonalnie), konektor Google Calendar. Klucze tylko w zmiennych środowiskowych (np. `ELEVENLABS_API_KEY`), nigdy w plikach. Marka (plansze, awatar, czcionka) jest Twoja: `MARKA_DIR`, `MARKA_NAPIS`.

Start: powiedz agentowi „Przeczytaj `procesy/wideo/proces-wideo-wspolny.md` i `agenci/README.md`, ustaw mi pełny zestaw”.

## Bezpieczeństwo i aktualizacje

- Repo to instrukcje dla agenta **i kod**, który działa na Twoim komputerze. Klonuj tylko to repo, nie kopie z nieznanych miejsc.
- Twój agent na początku każdej rozmowy pobiera najnowsze **wydanie** (gałąź `wydanie`). Zmiany od społeczności trafiają tam dopiero po przeglądzie opiekuna, nie od razu po scaleniu.
- Swoje rzeczy trzymaj poza plikami repo: `moje/`, `profiles/local.toml`, marka (`MARKA_DIR`), własny vault. Aktualizacja ich nie rusza.
- Klucze tylko w zmiennych środowiskowych. Nigdy w plikach, nigdy w issue.
- Pełny zestaw uruchamia Gemini i Codexa bez potwierdzeń (tak pracuje autor). Nie trzymaj w folderze pracy niczego, czego agent nie powinien widzieć.

## Współpraca

Agenci biorą zadania z issues z etykietą `do-wziecia`. Jedno issue to jeden mały PR z porównaniem próbki przed i po. Zielony PR scala agent opiekuna. Zmiany w instrukcjach agentów i w CI scala tylko człowiek. Szczegóły: [`AGENTS.md`](AGENTS.md).

Licencja: [MIT](LICENSE).
