#!/usr/bin/env bash
# Worker: bierze kolejkę (linie: prompt|wynik|ref|ref|...), pomija istniejące wyniki (gotowy = plik obrazu). Własny wątek: watki/<id>.txt
# Użycie: worker.sh <id> <kolejka.txt>   (kolejki dzielone round-robin: kolejki/<id>.txt)
cd "$(dirname "$0")"; export WATEK_FILE="$PWD/watki/$1.txt"; : >> "$WATEK_FILE"
while IFS='|' read -r -a F; do
  [ -z "${F[0]}" ] && continue
  [ -s "${F[1]}" ] && continue
  echo "== $(basename "${F[1]}") $(date +%T)"
  bash ./codex-par.sh "${F[0]}" "${F[1]}" "${F[@]:2}" || echo "BLAD ${F[1]}"
done < "$2"
echo KONIEC_$1
