#!/bin/bash
# Krok 2: szeroki research okresami. Gemini (agy) i Codex równolegle, każdy run we własnym folderze.
# Użycie: bash krok2.sh [--film FOLDER] [--dry-run {gemini|codex} OKRES]
# Loader działa także przy wywołaniu kopii skryptu z folderu filmu.
skrypt_dir=$(cd -- "$(dirname -- "$0")" && pwd) || exit 1
ustawienia_dir=$skrypt_dir
while [[ ! -f "$ustawienia_dir/film_ustawienia.py" ]]; do
  if [[ -f "$ustawienia_dir/narzedzia-wideo/film_ustawienia.py" ]]; then
    ustawienia_dir=$ustawienia_dir/narzedzia-wideo
    break
  fi
  rodzic=$(dirname -- "$ustawienia_dir")
  [[ "$rodzic" != "$ustawienia_dir" && "$rodzic" != . ]] || { echo "Brak film_ustawienia.py" >&2; exit 1; }
  ustawienia_dir=$rodzic
done
ustawienia=$(python "$ustawienia_dir/film_ustawienia.py" "$@") || exit $?
eval "$ustawienia"
set -- "${film_args[@]}"
cd -- "$folder_filmu" || exit 1
format_wyniku=narzedzia/format-wyniku.md
[[ -r "$format_wyniku" ]] || format_wyniku=$ustawienia_dir/research/format-wyniku.md
R=02-research
FMT=$(cat "$format_wyniku") || exit 1
log(){ echo "$(date '+%d.%m %H:%M:%S') $*" >> $R/postep.md; }

prompt_gemini(){ # $1 okres
cat <<P
Research do filmu dokumentalnego na YouTube (po polsku, ${dlugosc_filmu}) ${temat_filmu}. Szukamy szeroko, bez tezy. Ten przebieg dotyczy TYLKO okresu $1 (opis niżej, z mapy tematu).

Szukaj: fakty z datami, zdjęcia z epoki (z autorem), nagrania wideo, wywiady i wystąpienia z najlepszymi momentami (moment w sekundach + dosłowny cytat), archiwa (muzea, oral history, gazety, Wayback). Pomiń najbardziej znane, szukaj mniej oczywistych: klasyki podaj krótko, a resztę wysiłku przeznacz na rzeczy mało znane, ale sprawdzalne.

OPIS OKRESU:
$(cat $R/okresy/okres-$1.md)

$FMT
P
}

prompt_codex(){ # $1 okres
cat <<P
Research uzupełniający do filmu dokumentalnego ${temat_filmu} (YouTube, po polsku). Ten przebieg dotyczy TYLKO okresu $1. Inny agent szuka równolegle, więc szukaj samodzielnie i szeroko. Twoje mocne strony: fakty i oś czasu, prawdziwe zdjęcia z epoki (Commons, archiwa muzeów, agencje, kroniki szkolne, gazety), archiwa stron (Wayback Machine), dokumenty i oral history. Przy zdjęciach największa wersja pliku i wymiary. Pomiń najbardziej znane, szukaj mniej oczywistych.

NIE uruchamiaj poleceń powłoki, używaj tylko wyszukiwania w sieci.

OPIS OKRESU:
$(cat $R/okresy/okres-$1.md)

$FMT
P
}

run_agy(){ # $1 okres $2 model $3 folder
  d=$R/$3/okres-$1; mkdir -p $d
  prompt_gemini $1 > $d/prompt.md
  log "start $3 okres $1 ($2)"
  timeout 25m agy -p "$(cat $d/prompt.md)" --model $2 --print-timeout 20m --log-file $d/log.txt > $d/wynik.md 2> $d/err.txt
  log "koniec $3 okres $1 kod=$? bajty=$(wc -c < $d/wynik.md)"
}

run_codex(){ # $1 okres
  d=$R/codex/okres-$1; mkdir -p $d
  prompt_codex $1 > $d/prompt.md
  log "start codex okres $1"
  timeout 40m "$codex_exe" exec --skip-git-repo-check -m "$codex_model" -c tools.web_search=true -c model_reasoning_effort=\"medium\" -s danger-full-access -C "$(cygpath -w $d)" -o "$(cygpath -w $d/wynik.md)" - < $d/prompt.md > $d/log.txt 2>&1
  log "koniec codex okres $1 kod=$? bajty=$(wc -c < $d/wynik.md 2>/dev/null)"
}

# Gemini: okresy 1..8 na Neonie + okres 1 na Hydrogen High; po 3 naraz, starty co 10 s.
# Gdy film.json ma gemini_research_model: wszystkie okresy (liczba_okresow) tym modelem, po 3 naraz.
gemini_all(){
  if [[ -n "$gemini_research_model" ]]; then
    folder=gemini-${gemini_research_model#gemini-4-}
    for o in $(seq 1 $liczba_okresow); do
      run_agy $o $gemini_research_model $folder & sleep 10
      (( o % 3 == 0 )) && wait
    done
    wait; return
  fi
  run_agy 1 gemini-4-neon-medium gemini-neon & sleep 10
  run_agy 1 gemini-4-hydrogen-high gemini-hydrogen-high & sleep 10
  run_agy 2 gemini-4-neon-medium gemini-neon & sleep 10
  wait
  for grupa in "3 4 5" "6 7 8"; do
    for o in $grupa; do run_agy $o gemini-4-neon-medium gemini-neon & sleep 10; done
    wait
  done
}
# Codex: po 2 naraz
codex_all(){
  for o in $(seq 1 $liczba_okresow); do
    run_codex $o & sleep 5
    (( o % 2 == 0 )) && wait
  done
  wait
}
if [[ "$1" == --dry-run ]]; then
  if [[ $# != 3 || ! "$3" =~ ^[0-9]+$ || ! -r "$R/okresy/okres-$3.md" ]]; then
    echo "Użycie: krok2.sh [--film FOLDER] --dry-run {gemini|codex} OKRES" >&2
    exit 2
  fi
  case "$2" in
    gemini) prompt_gemini "$3" ;;
    codex) prompt_codex "$3" ;;
    *) echo "Nieznany prompt: $2" >&2; exit 2 ;;
  esac
  exit $?
fi
[[ $# == 0 ]] || { echo "Nieznane argumenty: $*" >&2; exit 2; }
for o in $(seq 1 $liczba_okresow); do
  [[ -r "$R/okresy/okres-$o.md" ]] || { echo "Brak $R/okresy/okres-$o.md" >&2; exit 1; }
done
log "KROK 2 start"
gemini_all & codex_all & wait
log "KROK 2 koniec"
