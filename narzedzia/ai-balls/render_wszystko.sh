#!/bin/bash
# Renderuje 3 filmy po kolei (jeden Blender naraz)
B="${BLENDER:-blender}"   # ścieżka do blender(.exe)
cd "$(dirname "$0")"
for n in runda short japonia; do
  rm -rf filmy/$n/klatki
  PROBKI=24 "$B" -b -P film.py -- $n > filmy/log-$n.txt 2>&1
  echo "$n $(ls filmy/$n/klatki | wc -l)" >> filmy/postep.txt
done
echo WSZYSTKO >> filmy/postep.txt
