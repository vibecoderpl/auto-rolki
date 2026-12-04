#!/usr/bin/env bash
# Obraz z Codexa w WĄTKU TELEDYSKU. Użycie: codex-obraz.sh <prompt.txt> <wynik.png> [ref ...]
# Wątek w pliku watek.txt; gdy pusty -> nowy wątek (id z logu).
set -e
D=$(cd "$(dirname "$0")" && pwd)
C="${CODEX_EXE:-codex}"   # ścieżka do codex(.exe), domyślnie z PATH
P=$1; OUT=$2; shift 2
REFS=(); for r in "$@"; do REFS+=(-i "$r"); done
LOG="$D/logi/$(basename "$OUT" .png).log"
WF="${WATEK_FILE:-$D/watek.txt}"; WATEK=$(cat "$WF" 2>/dev/null || true)
MARK=$(date +%s)
if [ -z "$WATEK" ]; then
  "$C" exec --skip-git-repo-check -c sandbox_mode='"read-only"' "${REFS[@]}" - < "$P" > "$LOG" 2>&1 || true
  WATEK=$(grep -i -m1 "session id" "$LOG" | grep -oE '[0-9a-f]{8}-[0-9a-f-]{27}' | head -1)
  echo "$WATEK" > "$WF"
else
  "$C" exec resume --skip-git-repo-check -c sandbox_mode='"read-only"' "$WATEK" - "${REFS[@]}" < "$P" > "$LOG" 2>&1 || true
fi
G=~/.codex/generated_images/$WATEK
NOWY=$(for f in "$G"/*.png; do [ $(stat -c %Y "$f") -ge $MARK ] && echo "$(stat -c %Y "$f") $f"; done 2>/dev/null | sort -n | tail -1 | cut -d' ' -f2-)
[ -z "$NOWY" ] && { echo "BRAK OBRAZU, log: $LOG"; tail -5 "$LOG"; exit 1; }
cp "$NOWY" "$OUT"; echo "OK $OUT <- $NOWY"
