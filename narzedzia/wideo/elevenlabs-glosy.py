"""Głosy postaci z ElevenLabs (gotowe głosy, bez klonowania). Najpierw liczy koszt, generuje dopiero z --tak.

python elevenlabs-glosy.py <folder_shorta>            -> pokazuje kwestie, znaki, kredyty, konto (bez generacji)
python elevenlabs-glosy.py <folder_shorta> --tak      -> generuje brakujące pliki glosy/<id>.mp3
Wejście w folderze: glosy.json  {"konto": "", "model": "eleven_flash_v2_5",
                                 "glosy": {"gpt": "<voice_id>", ...},
                                 "kwestie": [{"id": "01-gpt", "kula": "gpt", "tekst": "..."}]}
Klucz: zmienna środowiskowa ELEVENLABS_API_KEY, a przy kilku kontach ELEVENLABS_API_KEY_<konto> (wartości nigdy nie wypisujemy).
Plik, który już istnieje, nie jest generowany ponownie (poprawka tekstu = usuń plik i wygeneruj ponownie; zgoda użytkownika tylko gdy to kosztuje dodatkowe pieniądze, W1).
"""
import sys, os, json, subprocess, urllib.request, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

KREDYT_NA_ZNAK = {'eleven_flash_v2_5': 0.5, 'eleven_turbo_v2_5': 0.5, 'eleven_multilingual_v2': 1.0}


def klucz(konto):
    n = f'ELEVENLABS_API_KEY_{konto}' if konto else 'ELEVENLABS_API_KEY'
    v = os.environ.get(n)
    if not v: sys.exit(f'Brak zmiennej {n}')
    return v


def api(path, k, dane=None):
    r = urllib.request.Request('https://api.elevenlabs.io' + path, headers={'xi-api-key': k, 'Content-Type': 'application/json'},
                               data=json.dumps(dane).encode() if dane else None)
    return urllib.request.urlopen(r, timeout=120)


def main():
    folder = sys.argv[1]; tak = '--tak' in sys.argv
    cfg = json.load(open(os.path.join(folder, 'glosy.json'), encoding='utf-8'))
    model = cfg.get('model', 'eleven_flash_v2_5'); k = klucz(cfg['konto'])
    os.makedirs(os.path.join(folder, 'glosy'), exist_ok=True)
    do = [q for q in cfg['kwestie'] if not os.path.exists(os.path.join(folder, 'glosy', q['id'] + '.mp3'))]
    znaki = sum(len(q['tekst']) for q in do)
    sub = json.load(api('/v1/user/subscription', k))
    zostalo = sub['character_limit'] - sub['character_count']
    for q in do: print(f"{q['id']:<12} {q['kula']:<8} {len(q['tekst']):>4}  {q['tekst']}")
    print(f"\nDo generacji: {len(do)} kwestii, {znaki} znaków ≈ {znaki * KREDYT_NA_ZNAK.get(model, 1):.0f} kredytów ({model}).")
    print(f"Konto {cfg['konto']} ({sub.get('tier')}): zostało {zostalo} kredytów.")
    if not tak: print('Bez --tak: nic nie wygenerowano.'); return
    for q in do:
        audio = api(f"/v1/text-to-speech/{cfg['glosy'][q['kula']]}?output_format=mp3_44100_128", k,
                    {'text': q['tekst'], 'model_id': model, 'language_code': 'pl',
                     'voice_settings': cfg.get('ustawienia', {}).get(q['kula'], {'stability': 0.4, 'similarity_boost': 0.75, 'style': 0.3})}).read()
        open(os.path.join(folder, 'glosy', q['id'] + '.mp3'), 'wb').write(audio); print('OK', q['id'])


if __name__ == '__main__':
    main()
