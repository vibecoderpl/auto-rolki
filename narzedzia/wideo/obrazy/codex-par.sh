#!/usr/bin/env bash
# Obraz z Codexa w WĄTKU WORKERA. Użycie: codex-par.sh <prompt.txt> <wynik.png> [ref ...]
# Plik wątku z env WATEK_FILE (pusty/brak = nowy wątek, id z logu). Codex nie ma powłoki -> obraz z ~/.codex/generated_images/<wątek>/.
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
D=$skrypt_dir
P=$1; OUT=$2; shift 2
REFS=(); for r in "$@"; do REFS+=(-i "$r"); done
LOG="$D/logi/$(basename "$OUT" .png).log"
WF="${WATEK_FILE:-$D/watki/watek.txt}"; WATEK=$(cat "$WF" 2>/dev/null)
MARK=$(date +%s)
if [ -z "$WATEK" ]; then
  "$codex_exe" exec --skip-git-repo-check -m "$codex_model" -c sandbox_mode='"read-only"' "${REFS[@]}" - < "$P" > "$LOG" 2>&1
  WATEK=$(grep -i -m1 "session id" "$LOG" | grep -oE '[0-9a-f]{8}-[0-9a-f-]{27}' | head -1)
  echo "$WATEK" > "$WF"
else
  "$codex_exe" exec resume --skip-git-repo-check -c sandbox_mode='"read-only"' "$WATEK" - "${REFS[@]}" < "$P" > "$LOG" 2>&1
fi
G=~/.codex/generated_images/$WATEK
NOWY=$(for f in "$G"/*.png; do [ -f "$f" ] && [ $(stat -c %Y "$f") -ge $MARK ] && echo "$(stat -c %Y "$f") $f"; done 2>/dev/null | sort -n | tail -1 | cut -d' ' -f2-)
[ -z "$NOWY" ] && { echo "BRAK OBRAZU, log: $LOG"; tail -3 "$LOG"; exit 1; }
cp "$NOWY" "$OUT"; echo "OK $OUT"
