#!/bin/bash
# Jedno uruchomienie Gemini (Antigravity CLI) w podanym folderze, z ponowieniem przy błędach startu.
# Użycie: agy-run.sh <folder> <model> [plik_promptu=prompt.md] [wyjście=wynik.md]
# Folder = miejsce pracy (agy czyta/zapisuje tam pliki). Log: <folder>/log.txt, błędy: <folder>/err.txt.
# Znane błędy startu (ponawiamy do 3 razy, co 30 s): "empty conversation id", 404, brak modelu.
d="$1"; m="$2"; p="${3:-prompt.md}"; o="${4:-wynik.md}"
cd "$d" || exit 2
for proba in 1 2 3; do
  timeout 25m agy -p "$(cat "$p")" --model "$m" --print-timeout 20m --log-file log.txt > "$o" 2> err.txt
  kod=$?
  if grep -qiE "failed to start conversation|empty conversation id|404|not found" err.txt && [ ! -s "$o" ]; then
    echo "agy-run: błąd startu (próba $proba), ponawiam za 30 s" >&2; sleep 30; continue
  fi
  exit $kod
done
echo "agy-run: 3 nieudane starty" >&2; exit 3
