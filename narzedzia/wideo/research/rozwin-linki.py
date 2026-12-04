"""Zamienia przekierowania vertexaisearch.cloud.google.com/grounding-api-redirect/... na docelowe URL-e
w podanych plikach (kopia .przed-rozwinieciem obok). Użycie: python rozwin-linki.py plik1 [plik2 ...]"""
import re, sys, json, os, shutil, urllib.request, urllib.error, concurrent.futures as cf
sys.stdout.reconfigure(encoding='utf-8')
RX = re.compile(r'https://vertexaisearch\.cloud\.google\.com/grounding-api-redirect/[A-Za-z0-9_\-=%]+')
class NoRedir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None
op = urllib.request.build_opener(NoRedir)
def cel(u):
    try:
        op.open(urllib.request.Request(u, method='GET', headers={'User-Agent': 'Mozilla/5.0'}), timeout=20)
        return u, None
    except urllib.error.HTTPError as e:
        return u, e.headers.get('Location')
    except Exception:
        return u, None
pliki = sys.argv[1:]
urls = set()
for p in pliki: urls |= set(RX.findall(open(p, encoding='utf-8').read()))
with cf.ThreadPoolExecutor(8) as ex: mapa = dict(ex.map(cel, sorted(urls)))
ok = {k: v for k, v in mapa.items() if v}
json.dump(mapa, open(os.path.join(os.path.dirname(pliki[0]), 'linki-rozwiniete.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for p in pliki:
    shutil.copy(p, p + '.przed-rozwinieciem')
    s = open(p, encoding='utf-8').read()
    s = RX.sub(lambda m: ok.get(m.group(0), m.group(0)), s)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('przekierowań', len(urls), 'rozwiniętych', len(ok))
