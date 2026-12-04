"""Kontrola i czasy kwestii postaci: transkrypcja (faster-whisper) porównana z tekstem + długość, początek/koniec mowy
i obwiednia głośności co 1/30 s (do animacji ust), czasy słów (napisy w dymkach zgodne z mową).
python glosy-czasy.py <folder_shorta>   -> <folder>/czasy.json, raport zgodności tekstu
"""
import sys, os, json, subprocess, io, difflib, re
import numpy as np
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
SR, FPS = 16000, 30


def pcm(plik):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', plik, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def norm(t): return re.sub(r'[^\wąćęłńóśźż ]', '', t.lower()).split()


def main():
    folder = sys.argv[1]
    cfg = json.load(open(os.path.join(folder, 'glosy.json'), encoding='utf-8'))
    from faster_whisper import WhisperModel
    m = WhisperModel('large-v3-turbo', device='cpu', compute_type='int8')
    wynik = {}
    for q in cfg['kwestie']:
        p = os.path.join(folder, 'glosy', q['id'] + '.mp3')
        x = pcm(p); n = int(len(x) / SR * FPS)
        env = [float(np.sqrt(np.mean(x[int(i * SR / FPS):int((i + 1) * SR / FPS)] ** 2) + 1e-12)) for i in range(n)]
        mx = max(env) or 1; env = [round(e / mx, 3) for e in env]
        mowa = [i for i, e in enumerate(env) if e > 0.08]
        seg = list(m.transcribe(p, language='pl', word_timestamps=True)[0])
        txt = ' '.join(s.text.strip() for s in seg)
        slowa = [[round(w.start, 3), round(w.end, 3), w.word.strip()] for s in seg for w in s.words]
        zg = difflib.SequenceMatcher(None, norm(q['tekst']), norm(txt)).ratio()
        wynik[q['id']] = dict(kula=q['kula'], dl=round(len(x) / SR, 3), start=round(mowa[0] / FPS, 3) if mowa else 0,
                              koniec=round((mowa[-1] + 1) / FPS, 3) if mowa else 0, glosnosc=env, transkrypcja=txt, zgodnosc=round(zg, 2), slowa=slowa)
        print(f"{q['id']:<10} {wynik[q['id']]['dl']:>5.2f}s  zgodność {zg:.2f}  {'OK ' if zg >= 0.8 else 'SPRAWDŹ'}  {txt}")
    json.dump(wynik, open(os.path.join(folder, 'czasy.json'), 'w', encoding='utf-8'), ensure_ascii=False)


if __name__ == '__main__':
    main()
