"""Strona wyboru muzyki przez właściciela (zamiast oceny Gemini, propozycja 24.11).
Pokazuje utwory z 06-produkcja/muzyka/pliki-studio/ z odtwarzaczem i dla każdego rozdziału listę wyboru.
Zapis: 06-produkcja/muzyka/wybor-wlasciciela.json (rozdział -> plik).
Użycie (z folderu filmu): python -I muzyka-wybor.py [port=8840]"""
import json, sys, html, urllib.parse
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

FILM = Path.cwd()
M = FILM / '06-produkcja/muzyka'
P = M / 'pliki-studio'
OUT = M / 'wybor-wlasciciela.json'
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8840


def strona():
    wybor = json.load(open(M / 'wybor.json', encoding='utf-8'))
    obecny = json.load(open(OUT, encoding='utf-8')) if OUT.exists() else {}
    rozdzialy = [str(r['rozdzial']) for r in wybor['rozdzialy']]
    domyslne = {str(r['rozdzial']): Path(r['plik'] or '').name for r in wybor['rozdzialy']}
    pliki = sorted(p.name for p in P.glob('*.mp3'))
    utwory = ''.join(
        f'<div class="u"><b>{html.escape(Path(f).stem)}</b><audio controls preload="none" src="/a/{urllib.parse.quote(f)}"></audio></div>'
        for f in pliki)
    wiersze = ''
    for r in rozdzialy:
        akt = obecny.get(r) or domyslne.get(r, '')
        opcje = '<option value="">—</option>' + ''.join(
            f'<option{" selected" if f == akt else ""}>{html.escape(f)}</option>' for f in pliki)
        wiersze += f'<label>{"Hook" if r == "Hook" else "Rozdział " + r}<select name="{r}">{opcje}</select></label>'
    return f'''<!doctype html><meta charset="utf-8"><title>Muzyka</title>
<style>body{{font:15px system-ui;margin:24px;max-width:1100px;display:grid;grid-template-columns:1fr 360px;gap:32px}}
.u{{display:flex;align-items:center;gap:12px;justify-content:space-between;border-bottom:1px solid #eee;padding:4px 0}}
audio{{height:30px;width:300px}}label{{display:flex;justify-content:space-between;gap:8px;margin:6px 0}}
select{{width:230px}}button{{margin-top:12px;padding:8px 18px;font-size:15px}}#ok{{color:green}}</style>
<div><h2>Utwory</h2>{utwory}</div>
<form id="f"><h2>Wybór</h2>{wiersze}<button>Zapisz</button> <span id="ok"></span></form>
<script>f.onsubmit=async e=>{{e.preventDefault();const d=Object.fromEntries(new FormData(f));
await fetch('/zapisz',{{method:'POST',body:JSON.stringify(d)}});ok.textContent='Zapisane';}}</script>'''


class H(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith('/a/'):
            f = P / urllib.parse.unquote(self.path[3:])
            if f.parent != P or not f.exists():
                return self.send_error(404)
            b = f.read_bytes()
            self.send_response(200); self.send_header('Content-Type', 'audio/mpeg')
            self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
            return
        b = strona().encode('utf-8')
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        json.dump(d, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
        self.send_response(204); self.end_headers()


print(f'http://localhost:{PORT}', flush=True)
HTTPServer(('127.0.0.1', PORT), H).serve_forever()
