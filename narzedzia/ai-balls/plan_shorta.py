"""Plan shorta AI-balls z długości nagrań (seria „1 pytanie, 5 AI”): cięcia, dymki i plan dźwięku liczone z czasy.json.
Wspólne dla film.py (short_auto), nakladki.py (scen_auto) i dla pliku plan-dzwieku.json.

Folder shorta ma `short.json`:
  {"nazwa": "s04", "lok": "japonia|kuchnia|studio", "karta": ["linia 1", "linia 2"], "basal": "TAK|NIE",
   "reakcja": "06-claude"}
Kwestie 01..04 to GPT, Claude, Gemini, Kimi (id z glosy.json), `reakcja` = puenta po Basalu.

python plan_shorta.py <folder>   -> zapisuje plan-dzwieku.json i wypisuje plan ujęć
"""
import json, math, os, sys

KOLEJ = [('gpt', -1), ('claude', 1), ('gemini', -1), ('kimi', 1)]   # strona kamery z ukosa (Basal nigdy od strony kamery)
STRONA = dict(KOLEJ)
KARTA, ZAPAS, MIN_UJ, DZIEL, OGOLNY, BASAL, KONIEC = 1.5, 0.15, 1.8, 3.8, 1.5, 2.0, 0.6


def gora(x): return math.ceil(round(x * 10, 6)) / 10


def plan(fol):
    cfg = json.load(open(os.path.join(fol, 'short.json'), encoding='utf-8'))
    cz = json.load(open(os.path.join(fol, 'czasy.json'), encoding='utf-8'))
    kw = {q['id']: q for q in json.load(open(os.path.join(fol, 'glosy.json'), encoding='utf-8'))['kwestie']}
    mowcy = [q for q in kw.values() if q['id'] != cfg['reakcja']]
    uj, glosy, dymki = [('ogolny', 0.0, KARTA, None)], [], []
    t = KARTA
    for q in mowcy:
        k = q['kula']; d = cz[q['id']]['koniec']
        kon = max(t + MIN_UJ, gora(t + d + ZAPAS))
        if kon - t >= DZIEL:
            pol = max(t + MIN_UJ, min(kon - MIN_UJ, gora(t + (kon - t) * 0.48)))
            uj += [('ukos', t, pol, k), ('cu', pol, kon, k)]
        else:
            uj.append(('ukos', t, kon, k))
        glosy.append((t, q['id'])); dymki.append((q['id'], k, t, round(kon - 0.05, 2)))
        t = kon
    uj.append(('basal_patrz', t, t + OGOLNY, None)); t_patrz = t; t += OGOLNY
    uj.append(('basal', t, t + BASAL, None)); t_tab = t + 0.15; t_napis = t + 0.85; t_basal = t; t += BASAL
    r = kw[cfg['reakcja']]; dr = cz[r['id']]['koniec']
    kon = max(t + 1.4, gora(t + 0.1 + dr + KONIEC))
    uj.append(('reakcja', t, kon, r['kula'])); glosy.append((round(t + 0.1, 2), r['id'])); dymki.append((r['id'], r['kula'], t, kon))
    return dict(cfg=cfg, uj=uj, glosy=glosy, dymki=dymki, t_patrz=t_patrz, t_tab=round(t_tab, 2), t_napis=round(t_napis, 2),
                t_basal=t_basal, dl=kon)


def plan_dzwieku(p, muzyka):
    ef = [dict(t=0.0, plik='sfx/whoosh.wav', g=0.45)]
    for _, a, _, _ in p['uj'][1:]: ef.append(dict(t=round(a, 2), plik='sfx/whoosh.wav', g=0.3 if a == KARTA else 0.2))
    for _, _, a, _ in p['dymki']: ef.append(dict(t=round(a + (0.1 if a == p['uj'][-1][1] else 0), 2), plik='sfx/pop.wav', g=0.35))
    tt = p['t_tab']
    ef += [dict(t=round(p['t_patrz'] + 0.1, 2), plik='sfx/ding.wav', g=0.25), dict(t=tt, plik='sfx/boing.wav', g=0.4),
           dict(t=round(tt + 0.2, 2), plik='sfx/flip.wav', g=0.55), dict(t=round(tt + 0.65, 2), plik='sfx/stuk.wav', g=0.7),
           dict(t=p['t_napis'], plik='sfx/pop.wav', g=0.3)]
    return dict(dl=p['dl'], muzyka=muzyka, glosy=[dict(t=round(a, 2), plik=f'glosy/{g}.mp3') for a, g in p['glosy']],
                efekty=sorted(ef, key=lambda e: e['t']))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    fol = sys.argv[1]; p = plan(fol)
    muz = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shorty', '01-pierwszy', 'plan-dzwieku.json'), encoding='utf-8'))['muzyka']
    json.dump(plan_dzwieku(p, muz), open(os.path.join(fol, 'plan-dzwieku.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    for u in p['uj']: print(f'  {u[1]:5.2f}–{u[2]:5.2f}  {u[2] - u[1]:4.2f} s  {u[0]} {u[3] or ""}')
    print(f'Długość: {p["dl"]:.1f} s ({"OK" if 22 <= p["dl"] <= 26 else "poza 22–26 s"}); plan-dzwieku.json zapisany')
