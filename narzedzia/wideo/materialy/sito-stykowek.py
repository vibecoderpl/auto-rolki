"""Pierwsze sito klatek (W2): przygotowanie partii stykówek dla Gemini (agy) i kontrola wyników. Bez modelu.
Użycie:
  python sito-stykowek.py przygotuj <folder_material> [max_arkuszy_na_nagranie=6] [na_partie=10]
      czyta <folder>/stykowki/<id>-NN.jpg i <folder>/360/meta.json, tworzy <folder>/sito/partia-NN/ (kopie jpg + prompt.md)
  python sito-stykowek.py zloz <folder_material>   (wyniki + meta -> momenty.jsonl, momenty.md)
  python sito-stykowek.py kontrola <folder_material>
      sprawdza <folder>/sito/partia-*/wynik.md: puste, ciągi NUL/spacji (Gemini Hydrogen ucinał tak wynik), brak pozycji dla arkuszy;
      zapisuje <folder>/sito/kontrola.txt i wypisuje partie do powtórki (kod wyjścia 1, gdy są).
Czasy klatek są wypisane na stykówkach przez skrypt; Gemini tylko je odczytuje (W4)."""
import sys, json, re, shutil
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PROMPT = """Jesteś pierwszym sitem klatek do filmu dokumentalnego na YouTube (po polsku) o robotach w Chinach. Ton filmu: ładnie i zabawnie. W tym folderze są stykówki (pliki .jpg): każda to siatka klatek z jednego nagrania, pod każdą klatką czas w sekundach od początku nagrania.

Obejrzyj KAŻDY plik z listy niżej. Dla każdego pliku jedna linia JSON (blok ```jsonl), pola:
{"plik":"<nazwa pliku>","id":"<część przed myślnikiem>","co_widac":"<1 zdanie po polsku>","momenty":[{"od":<s>,"do":<s>,"co":"<krótko>","sila":"mocny|zabawny|zwykly"}],"logo_w_kadrze":"<np. CCTV, Douyin, Kuaishou, znak wodny, napisy; albo brak>","ludzie":"<kogo widać, jeśli rozpoznawalny; albo null>","pasuje_do_opisu":true|false,"uwagi":"<np. słaba jakość, ekran prezentacji, sama mowa>"}

Zasady: czasy odczytuj tylko z podpisów pod klatkami. Maks. 3 momenty na plik, tylko naprawdę dobre (ruch robota, salto, upadek, walka, tłum robotów, cena na ekranie, reakcja ludzi). Nie zgaduj nazw robotów, jeśli ich nie widać. Pisz krótko, bez długich ciągów spacji. Nie uruchamiaj poleceń. Odpowiedz samym blokiem jsonl.

PLIKI (id: opis z researchu):
"""

def przygotuj(d, max_ark=6, na_partie=10):
    d = Path(d); meta = json.loads((d / '360' / 'meta.json').read_text(encoding='utf-8'))
    ark = {}
    for p in sorted((d / 'stykowki').glob('*.jpg')):
        m = re.match(r'(.+)-(\d+)\.jpg$', p.name)
        if m: ark.setdefault(m.group(1), []).append(p)
    wybrane = []
    for vid, lst in ark.items():
        if len(lst) > max_ark:
            krok = (len(lst) - 1) / (max_ark - 1)
            lst = [lst[round(i * krok)] for i in range(max_ark)]
        wybrane += [(vid, p) for p in lst]
    out = d / 'sito'; out.mkdir(exist_ok=True)
    for n in range(0, len(wybrane), na_partie):
        pd = out / f'partia-{n // na_partie + 1:02d}'; pd.mkdir(exist_ok=True)
        linie = []
        for vid, p in wybrane[n:n + na_partie]:
            shutil.copy(p, pd / p.name)
            m = meta.get(vid, {})
            linie.append(f"- {p.name} ({vid}): {m.get('tytul') or ''} | autor: {m.get('autor') or ''} | okres {m.get('okres')}")
        (pd / 'prompt.md').write_text(PROMPT + '\n'.join(linie) + '\n', encoding='utf-8', newline='\n')
    print('arkuszy', len(wybrane), 'partii', (len(wybrane) + na_partie - 1) // na_partie)

def kontrola(d):
    d = Path(d) / 'sito'; zle = []; raport = []
    for pd in sorted(d.glob('partia-*')):
        w = pd / 'wynik.md'; pliki = sorted(p.name for p in pd.glob('*.jpg'))
        if not w.exists() or w.stat().st_size == 0: zle.append(pd.name); raport.append(f'{pd.name}: brak/pusty'); continue
        t = w.read_text(encoding='utf-8', errors='replace')
        if '\x00' in t or re.search(r'[ \t]{200,}', t): zle.append(pd.name); raport.append(f'{pd.name}: NUL/ciąg spacji'); continue
        ok = set()
        for l in t.splitlines():
            l = l.strip().rstrip(',')
            if l.startswith('{'):
                try: ok.add(json.loads(l).get('plik'))
                except Exception: pass
        brak = [p for p in pliki if p not in ok]
        if brak: zle.append(pd.name); raport.append(f'{pd.name}: brak {len(brak)}/{len(pliki)}')
        else: raport.append(f'{pd.name}: OK {len(pliki)}')
    (d / 'kontrola.txt').write_text('\n'.join(raport) + '\n', encoding='utf-8', newline='\n')
    print('\n'.join(raport)); print('DO_POWTORKI', ' '.join(zle))
    sys.exit(1 if zle else 0)

def zloz(d):
    """Łączy wyniki sita z 360/meta.json -> <folder>/momenty.jsonl i momenty.md (mocne i zabawne najpierw)."""
    d = Path(d); meta = json.loads((d / '360' / 'meta.json').read_text(encoding='utf-8'))
    wiersze, arkusze = [], []
    for w in sorted((d / 'sito').glob('partia-*/wynik.md')):
        for l in w.read_text(encoding='utf-8', errors='replace').splitlines():
            l = l.strip().rstrip(',')
            if not l.startswith('{'): continue
            try: x = json.loads(l)
            except Exception: continue
            m = meta.get(x.get('id'), {}); arkusze.append(x)
            for mo in x.get('momenty') or []:
                wiersze.append({'id': x.get('id'), 'od': mo.get('od'), 'do': mo.get('do'), 'co': mo.get('co'), 'sila': mo.get('sila'),
                                'logo': x.get('logo_w_kadrze'), 'okres': m.get('okres'), 'autor': m.get('autor'), 'url': m.get('url'),
                                'wys': m.get('wysokosc_oryginalu'), 'plik': m.get('plik'), 'arkusz': x.get('plik')})
    kol = {'mocny': 0, 'zabawny': 1, 'zwykly': 2}
    wiersze.sort(key=lambda r: (kol.get(r['sila'], 3), str(r['okres']), str(r['id']), r['od'] or 0))
    with open(d / 'momenty.jsonl', 'w', encoding='utf-8', newline='\n') as f:
        for r in wiersze: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    md = ['# Momenty z sita klatek (Gemini Hydrogen, czasy ze stykówek)', '',
          f'{len(wiersze)} momentów z {len({r["id"] for r in wiersze})} nagrań. Pełne dane: `momenty.jsonl`.', '',
          '| siła | okres | id | od–do s | co | logo w kadrze | wys. | autor |', '|---|---|---|---|---|---|---|---|']
    for r in wiersze:
        md.append(f"| {r['sila']} | {r['okres']} | {r['id']} | {r['od']}–{r['do']} | {r['co']} | {r['logo']} | {r['wys']} | {r['autor']} |")
    (d / 'momenty.md').write_text('\n'.join(md) + '\n', encoding='utf-8', newline='\n')
    from collections import Counter
    print('momentów', len(wiersze), Counter(r['sila'] for r in wiersze))

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['przygotuj']: przygotuj(a[1], *(int(x) for x in a[2:4]))
    elif a[:1] == ['zloz']: zloz(a[1])
    elif a[:1] == ['kontrola']: kontrola(a[1])
    else: raise SystemExit(__doc__)
