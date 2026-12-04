#!/usr/bin/env bash
# Dokańcza krok 7: ilustracje (faza 1), potem plate (faza 2), potem kopie plate dla scen bez ludzi. Pomija istniejące pliki.
# Użycie: wznow.sh [epoch_startu]  (czeka do tej chwili, np. po limicie Codexa)
cd "$(dirname "$0")"
[ -n "$1" ] && while [ $(date +%s) -lt "$1" ]; do sleep 30; done
for faza in il pl; do
  for i in 1 2 3 4; do bash worker.sh $faza$i kolejki/$faza-$i.txt > logi/worker-$faza$i.log 2>&1 & done; wait
done
for n in $(cat ilustracje/bez_ludzi.txt); do [ -s ilustracje/$n.png ] && [ ! -s ilustracje/${n}_plate.png ] && cp ilustracje/$n.png ilustracje/${n}_plate.png; done
echo "KONIEC_KROK7 $(date +%T)" > logi/krok7-koniec.txt
