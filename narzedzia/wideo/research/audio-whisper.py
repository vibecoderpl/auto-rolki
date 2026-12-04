"""Transkrypty z dźwięku, gdy YouTube blokuje napisy (proces filmów v74, krok 2.5). Wspólna wersja (28.11).
Użycie (python z faster-whisper, np. systemowy, nie venv yt-transkrypcja):
  python audio-whisper.py <lista-id.txt> <wyniki.jsonl> <folder transkryptów> <folder audio> <yt-dlp> [--przerwa 6-14] [--model large-v3-turbo]
Dla każdego id bez transkryptu: pobiera sam dźwięk (bez logowania i cookies), faster-whisper lokalnie (CPU) -> <id>.md
w formacie transkrypty.py. Dźwięk zostaje do sprawdzenia, kasuje się go osobno.
Kod wyjścia 2 = YouTube blokuje także dźwięk (bot/IP/429): reszta zostaje na liście, ponów później."""
import json, os, re, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yt_pobieranie import czekaj, czy_blokada, przerwa_z_ustawien

def main(argv):
    flagi = {}
    poz = []
    i = 0
    while i < len(argv):
        if argv[i] in ('--przerwa', '--model') and i + 1 < len(argv):
            flagi[argv[i]] = argv[i + 1]; i += 2
        else:
            poz.append(argv[i]); i += 1
    if len(poz) != 5:
        raise SystemExit(__doc__)
    lista, wyniki, out, audio, ytdlp = poz
    przedzial = przerwa_z_ustawien(flagi.get('--przerwa'))
    nazwa_modelu = flagi.get('--model', os.environ.get('WHISPER_MODEL', 'large-v3-turbo'))
    os.makedirs(out, exist_ok=True); os.makedirs(audio, exist_ok=True)
    meta = {}
    if os.path.exists(wyniki):
        for l in open(wyniki, encoding='utf-8'):
            r = json.loads(l); meta[r['id']] = r
    ids = [x.strip() for x in open(lista, encoding='utf-8') if x.strip()]
    model = None
    def czas(s):
        s = int(s); return f"{s//3600}:{s%3600//60:02d}:{s%60:02d}" if s >= 3600 else f"{s//60}:{s%60:02d}"
    for n, v in enumerate(ids, 1):
        plik = os.path.join(out, v + '.md')
        if os.path.exists(plik): continue
        a = next((os.path.join(audio, f) for f in os.listdir(audio) if f.startswith(v + '.') and not f.endswith(('.part', '.tmp'))), None)
        if not a:
            czekaj(przedzial)
            p = subprocess.run([ytdlp, '-f', 'bestaudio[ext=m4a]/bestaudio', '-o', os.path.join(audio, v + '.%(ext)s'),
                                f'https://www.youtube.com/watch?v={v}'], capture_output=True, text=True, errors='replace')
            if czy_blokada(p.stderr):
                print(f'{n} {v} BLOKADA (dźwięk)', flush=True); return 2
            a = next((os.path.join(audio, f) for f in os.listdir(audio) if f.startswith(v + '.') and not f.endswith(('.part', '.tmp'))), None)
            if not a:
                print(f'{n} {v} brak audio: {p.stderr[-200:]}', flush=True); continue
        if model is None:
            from faster_whisper import WhisperModel
            model = WhisperModel(nazwa_modelu, device='cpu', compute_type='int8', cpu_threads=6, local_files_only=True)
        t0 = time.time()
        try:
            segs, info = model.transcribe(a, word_timestamps=True, vad_filter=True, beam_size=1)
            segs = list(segs)
        except RuntimeError as e:  # mkl_malloc przy braku RAM: pomiń, następny przebieg ponowi
            print(f'{n} {v} BŁĄD PAMIĘCI: {e}', flush=True); time.sleep(60); continue
        m = meta.get(v, {})
        linie = [f"# {m.get('tytul', v)}",
                 f"kanał: {m.get('kanal', '?')} | okres: {m.get('okres', '?')} | https://www.youtube.com/watch?v={v} | długość {czas(m.get('dlugosc_s', 0))} | whisper {nazwa_modelu}", '']
        for s in segs:
            linie.append(f"[{czas(s.start)}] {s.text.strip()}")
        open(plik + '.tmp', 'w', encoding='utf-8', newline='\n').write('\n'.join(linie) + '\n')
        os.replace(plik + '.tmp', plik)
        print(f'{n}/{len(ids)} {v} gotowe ({int(time.time()-t0)} s)', flush=True)
    print('KONIEC', flush=True)
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
