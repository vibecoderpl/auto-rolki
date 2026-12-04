"""Krok 2.4: sprawdzenie skryptem, bez modelu.
Zbiera bloki jsonl z 02-research/<narzedzie>/okres-N/wynik.md -> 02-research/wszystko.jsonl (pole "narzedzie" = folder).
Sprawdza: link żyje, powtórki URL, dla YouTube: czy cytat pada w transkrypcie i w którym momencie (t_znalezione).
Uruchamiać pythonem z narzedzia/yt-transkrypcja/.venv (youtube_transcript_api)."""
import json, os, re, sys, glob, socket, urllib.request, urllib.error, difflib, concurrent.futures as cf
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from film_ustawienia import wczytaj
USTAWIENIA, _ = wczytaj(sys.argv[1:])
R = os.path.join(str(USTAWIENIA['folder_filmu']), '02-research')  # --film <folder> albo FILM_DIR
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'

def zbierz():
    out = []
    for p in sorted(glob.glob(os.path.join(R, '*', 'okres-*', 'wynik.md'))):
        narz = os.path.basename(os.path.dirname(os.path.dirname(p)))
        txt = open(p, encoding='utf-8', errors='replace').read()
        bloki = re.findall(r'```(?:jsonl|json)?\s*\n(.*?)```', txt, re.S) or [txt]
        zle = 0
        for b in bloki:
            for line in b.splitlines():
                line = line.strip().rstrip(',')
                if not line.startswith('{'): continue
                try: d = json.loads(line)
                except Exception: zle += 1; continue
                d['narzedzie'] = narz; d['plik'] = os.path.relpath(p, R)
                out.append(d)
        print(f'{os.path.relpath(p, R)}: {sum(1 for d in out if d["plik"]==os.path.relpath(p,R))} poz., złych linii {zle}')
    return out

def link(u):
    for m in ('HEAD', 'GET'):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, method=m, headers={'User-Agent': UA}), timeout=20) as r:
                return r.status
        except urllib.error.HTTPError as e:
            if m == 'HEAD' and e.code in (400, 403, 404, 405, 429, 501): continue
            return e.code
        except Exception as e:
            if m == 'HEAD': continue
            return 'ERR'
    return 'ERR'

def kat(s):
    if isinstance(s, int) and s < 400: return 'OK'
    if s in (401, 403, 429, 451, 'ERR'): return 'NIEZNANY'
    return 'MARTWY'

def vid(u):
    m = re.search(r'(?:youtu\.be/|[?&]v=|/(?:shorts|live|embed)/)([\w-]{11})', u or '')
    return m.group(1) if m else None

TR = {}
CACHE = os.path.join(R, 'yt-dlp', 'transkrypty')
BLOK = [False]
def sek(x):
    t = 0
    for p in x.split(':'): t = t * 60 + int(p)
    return t
def transkrypt(v):
    if v in TR: return TR[v]
    p = os.path.join(CACHE, v + '.md')
    if os.path.exists(p):
        seg = []
        for line in open(p, encoding='utf-8'):
            m = re.match(r'\[(\d+(?::\d+)+)\] (.*)', line)
            if m: seg.append((sek(m.group(1)), m.group(2)))
        TR[v] = seg; return seg
    if BLOK[0] or os.environ.get('BEZ_POBIERANIA'): TR[v] = 'blok'; return 'blok'
    try:
        import time; time.sleep(8)
        from youtube_transcript_api import YouTubeTranscriptApi
        tl = YouTubeTranscriptApi().list(v)
        try: t = tl.find_transcript(['en'])
        except Exception: t = next(iter(tl))
        seg = [(s.start, s.text) for s in t.fetch()]
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(f'# (pobrane przy sprawdzaniu)\n{v}\n\n')
            for st, tx in seg: f.write(f'[{int(st)//60}:{int(st)%60:02}] {tx}\n')
        TR[v] = seg
    except Exception as e:
        if type(e).__name__ in ('IpBlocked', 'RequestBlocked'): BLOK[0] = True; TR[v] = 'blok'
        else: TR[v] = None
    return TR[v]

def norm(s): return re.sub(r'[^a-z0-9 ]', '', (s or '').lower().replace('\n', ' '))

def szukaj_cytatu(v, cytat):
    seg = transkrypt(v)
    if seg == 'blok': return 'do sprawdzenia (blokada YT)', None, 0
    if seg is None: return 'brak transkryptu', None, 0
    c = norm(cytat).split()
    if len(c) < 3: return 'cytat za krótki', None, 0
    # okno słów z transkryptu, dopasowanie rozmyte
    words = []
    for st, tx in seg:
        for w in norm(tx).split(): words.append((st, w))
    n = len(c); best = (0, None)
    ws = [w for _, w in words]
    for i in range(0, max(1, len(ws) - n + 1)):
        r = difflib.SequenceMatcher(None, c, ws[i:i + n]).ratio()
        if r > best[0]: best = (r, words[i][0])
        if r > 0.95: break
    stan = 'jest' if best[0] >= 0.8 else ('podobny' if best[0] >= 0.6 else 'NIE MA')
    return stan, best[1], round(best[0], 2)

if __name__ == '__main__':
    items = zbierz()
    urls = sorted({d.get('url') for d in items if d.get('url')})
    with cf.ThreadPoolExecutor(12) as ex: st = dict(zip(urls, ex.map(link, urls)))
    licz = {}
    for d in items:
        u = d.get('url'); d['link'] = kat(st.get(u)) if u else 'BRAK'
        licz[u] = licz.get(u, 0) + 1
    jobs = [d for d in items if vid(d.get('url')) and d.get('cytat')]
    def chk(d):
        stan, t, r = szukaj_cytatu(vid(d['url']), d['cytat'])
        d['cytat_stan'], d['t_znalezione'], d['cytat_zgodnosc'] = stan, (int(t) if t is not None else None), r
    for d in jobs: chk(d)
    for d in items: d['powtorki_url'] = licz.get(d.get('url'), 0)
    with open(os.path.join(R, 'wszystko.jsonl'), 'w', encoding='utf-8', newline='\n') as f:
        for d in items: f.write(json.dumps(d, ensure_ascii=False) + '\n')
    from collections import Counter
    print('pozycji', len(items), 'linki', Counter(d['link'] for d in items))
    print('cytaty', Counter(d.get('cytat_stan') for d in jobs))
    print('wg narzędzia', Counter(d['narzedzie'] for d in items))
