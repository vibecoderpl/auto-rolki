#!/bin/bash
# Krok 2.3: Gemini czyta transkrypty yt-dlp (okresami) i wskazuje najlepsze momenty.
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
R=02-research; M=${MODEL:-gemini-4-neon-medium}; F=${FOLDER:-gemini-momenty}
log(){ echo "$(date '+%d.%m %H:%M:%S') $*" >> $R/postep.md; }
for o in ${OKRESY:-1 2 3 4 5 6 7 8}; do
  d=$R/$F/okres-$o; mkdir -p $d/transkrypty
  for f in $R/yt-dlp/transkrypty/*.md; do grep -q "| okres: $o |" "$f" && cp "$f" $d/transkrypty/; done
  n=$(ls $d/transkrypty | wc -l)
  cat > $d/prompt.md <<P
W folderze ./transkrypty jest $n transkryptów filmów z YouTube (okres $o ${opis_okresu}; opis okresu niżej). Przeczytaj WSZYSTKIE pliki. Każdy ma w nagłówku tytuł, kanał i link, a w treści znaczniki czasu [m:ss].

Zadanie: wybierz najlepsze momenty do filmu dokumentalnego: zdania ${glos_momentow} albo świadków ($swiadkowie), które są mocne, zaskakujące, zabawne albo wzruszające i dobrze brzmią jako krótki klip 5–20 s. Pomiń najbardziej znane, szukaj mniej oczywistych. Pomiń narratorów-youtuberów, AI-głosy i streszczenia: tylko prawdziwe wypowiedzi. Celuj w 20–40 momentów.

Dla każdego momentu: "url" = link z pliku, "t" = sekunda z najbliższego znacznika [m:ss] przed cytatem, "cytat" = DOSŁOWNIE z transkryptu (bez poprawiania), "typ":"wywiad", "autor" = kto mówi + kanał, "opis" = jedno zdanie po polsku, dlaczego to dobry moment.

OPIS OKRESU:
$(cat $R/okresy/okres-$o.md)

$(cat "$format_wyniku")
Uwaga: w tym zadaniu NIE szukasz w sieci, tylko czytasz pliki z ./transkrypty.
P
  log "start $F okres $o ($M, $n transkryptów)"
  (cd $d && timeout 25m agy -p "$(cat prompt.md)" --model $M --print-timeout 20m --log-file log.txt > wynik.md 2> err.txt)
  log "koniec $F okres $o kod=$? bajty=$(wc -c < $d/wynik.md)"
  sleep 5
done
