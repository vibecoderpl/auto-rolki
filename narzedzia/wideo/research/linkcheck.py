import re, sys, urllib.request, urllib.error, concurrent.futures as cf, socket

src, out = sys.argv[1], sys.argv[2]
text = open(src, encoding='utf-8').read()
urls = sorted(set(re.findall(r'\]\((https?://[^)\s]+)\)', text)))
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'

def check(u):
    for method in ('HEAD', 'GET'):
        try:
            req = urllib.request.Request(u, method=method, headers={'User-Agent': UA, 'Accept': '*/*'})
            with urllib.request.urlopen(req, timeout=20) as r:
                return u, r.status
        except urllib.error.HTTPError as e:
            if method == 'HEAD' and e.code in (403, 405, 400, 404, 429, 501):
                continue
            return u, e.code
        except (urllib.error.URLError, socket.timeout, ConnectionError, OSError) as e:
            if method == 'HEAD':
                continue
            return u, 'ERR ' + type(getattr(e, 'reason', e)).__name__
    return u, 'ERR'

with cf.ThreadPoolExecutor(12) as ex:
    res = list(ex.map(check, urls))

def kat(s):
    if isinstance(s, int) and s < 400: return 'OK'
    if s in (401, 403, 429, 451) or s == 'ERR': return 'NIEZNANY'
    return 'MARTWY'

with open(out, 'w', encoding='utf-8') as f:
    for u, s in sorted(res, key=lambda x: kat(x[1])):
        f.write(f'{kat(s)}\t{s}\t{u}\n')
from collections import Counter
print(Counter(kat(s) for _, s in res), len(urls))
