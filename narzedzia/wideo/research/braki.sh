#!/bin/bash
# Krok 4a: dosłukanie braków. Gemini Neon w 2 połowach, potem (osobno) Codex na to, czego brak.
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
R=02-research; L=$R/braki-gemini/lista.txt
log(){ echo "$(date '+%d.%m %H:%M:%S') $*" >> $R/postep.md; }
n=$(wc -l < $L); h=$(( (n+1)/2 ))
i=0
for part in "1,${h}p" "$((h+1)),${n}p"; do
  i=$((i+1)); d=$R/braki-gemini/okres-$i; mkdir -p $d
  cat > $d/prompt.md <<P
Do filmu dokumentalnego ${temat_filmu} brakuje konkretnych PRAWDZIWYCH zdjęć albo nagrań z epoki. Dla każdej sceny niżej znajdź 2–4 kandydatów. Ważne: zdjęcie z TEGO czasu (nie współczesne), ostre, jak największe (podaj bezpośredni link do pliku obrazu, jeśli go widzisz, i wymiary w px), autor i źródło. Bez filtra licencji (prawo cytatu): agencje, Getty, AP, archiwa, Commons, gazety, aukcje, kroniki — wszystko się liczy, zawsze z autorem. Nie wymyślaj URL-i.

SCENY (numer sceny na początku linii):
$(sed -n "$part" $L)

$(cat "$format_wyniku")
Dodatkowe pole w każdej linii: "scena":"<numer sceny, np. 029>". Pole "okres" wpisz "braki".
P
  log "start braki-gemini cz. $i"
  timeout 25m agy -p "$(cat $d/prompt.md)" --model ${MODEL:-gemini-4-neon-medium} --print-timeout 20m --log-file $d/log.txt > $d/wynik.md 2> $d/err.txt
  log "koniec braki-gemini cz. $i kod=$? bajty=$(wc -c < $d/wynik.md)"
  sleep 5
done
