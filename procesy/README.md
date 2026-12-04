# Procesy

Proces to instrukcja dla agentów: kroki, reguły i powody. Kod jest osobno w `narzedzia/`, agenci w `agenci/`.

| Folder | Co robi |
|---|---|
| `wideo/` | proces autora: film dokumentalny, shorty, teledysk, AI-balls, RoboNews (część wspólna + plik formatu) |

## Dodaj swój proces

1. Nowy folder `procesy/<nazwa>/` (np. `grafiki-dla-sklepow`).
2. `README.md`: co powstaje, jakie narzędzia, jedna komenda albo prompt na start.
3. Proces jako kroki: kto robi (agent, Codex, Gemini, Ty), wejście, wyjście, kontrola.
4. Kod wspólny z innymi procesami trafia do `narzedzia/<nazwa>/`, nie do folderu procesu.
5. Zero kluczy, kont i cudzych materiałów. Klucze tylko ze zmiennych środowiskowych.
6. Wyślij PR. Mały PR (do 400 linii, 15 plików) przechodzi automatyczną kontrolę.
