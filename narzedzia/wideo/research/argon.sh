#!/bin/bash
# Jeden przebieg Argona (rzadko, v25): okres $1, ten sam prompt co Neon, osobny folder.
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
[[ "$1" =~ ^[0-9]+$ ]] || { echo "Użycie: argon.sh [--film FOLDER] OKRES" >&2; exit 2; }
R=02-research; o=$1; d=$R/gemini-argon/okres-$o; mkdir -p $d
cp $R/gemini-neon/okres-$o/prompt.md $d/prompt.md
echo "$(date '+%d.%m %H:%M:%S') start gemini-argon okres $o" >> $R/postep.md
timeout 25m agy -p "$(cat $d/prompt.md)" --model gemini-4-argon-medium --print-timeout 20m --log-file $d/log.txt > $d/wynik.md 2> $d/err.txt
echo "$(date '+%d.%m %H:%M:%S') koniec gemini-argon okres $o kod=$? bajty=$(wc -c < $d/wynik.md)" >> $R/postep.md
