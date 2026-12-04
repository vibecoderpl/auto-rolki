"""Nakładki 2D (dymki, tablica wyników, napisy) na klatki z film.py i montaż do MP4 (h264_amf).
python nakladki.py <nazwa>    -> filmy/<nazwa>.mp4
Dymek trzyma się kuli dzięki filmy/<nazwa>/pozycje.json (pozycja czubka kuli na ekranie w każdej klatce).
"""
import sys, os, json, math, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

DIR = os.path.dirname(os.path.abspath(__file__))
NAZWA = sys.argv[1]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'wideo', 'render'))
from fonty import sciezka as _font  # noqa: E402
def F(rozm, gruby=True): return ImageFont.truetype(_font('seguibl.ttf' if gruby else 'segoeuib.ttf'), int(rozm))

KOLOR = {'gpt': (16, 163, 127), 'claude': (217, 119, 87), 'gemini': (66, 133, 244), 'kimi': (30, 30, 34), 'basal': (212, 33, 61)}
IMIE = {'gpt': 'ChatGPT', 'claude': 'Claude', 'gemini': 'Gemini', 'kimi': 'Kimi', 'basal': 'Basal'}

GPT_ESEJ = ("Świetne pytanie! Zanim odpowiem, warto zauważyć, że kwestia ta ma wiele wymiarów: historyczny, "
            "kulturowy, ekonomiczny i emocjonalny. Po pierwsze, należy rozważyć kontekst. Po drugie, różne źródła "
            "podają różne dane. Po trzecie, zależy to od indywidualnych preferencji. Podsumowując: to zależy. "
            "Czy chcesz, żebym przygotował tabelę porównawczą? Mogę też napisać wiersz. Albo plan w 12 krokach. "
            "Daj znać! Pamiętaj, że jestem tylko modelem językowym i mogę się mylić. ")


def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3


def pop(t, dl=0.25):
    """Sprężyste wejście 0→1 z przestrzeleniem."""
    if t <= 0: return 0.0
    if t >= dl: return 1.0
    x = t / dl
    return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2 if x < 1 else 1.0


def zawin(d, tekst, font, szer):
    linie, akt = [], ''
    for slowo in tekst.split(' '):
        prob = (akt + ' ' + slowo).strip()
        if d.textlength(prob, font=font) <= szer: akt = prob
        else:
            if akt: linie.append(akt)
            akt = slowo
    if akt: linie.append(akt)
    return linie


def dymek(img, d, cx, cy_top, tekst, t, W, H, kolor_ramki, imie=None, typ=True, maxw=0.34, rozm=0.032, wys_max=0.42, scroll=False, kierunek=0, odkryj=None, gora=0.0):
    """Biały dymek nad kulą. typ: pisanie znak po znaku; scroll: ściana tekstu przewija się (gag GPT)."""
    s = pop(t)
    if s <= 0: return
    cps = 45
    if odkryj:   # słowo pojawia się, gdy pada w nagraniu (czasy z Whispera, lokalne względem startu dymka)
        sl = tekst.split(); widoczny = ' '.join(sl[:max(1, sum(1 for c in odkryj if c <= t))])
    else:
        widoczny = tekst if not typ else tekst[:max(1, int(t * cps))]
    font = F(H * rozm, False)
    szer = int(W * maxw)
    linie = zawin(d, widoczny, font, szer - 40)
    lh = int(H * rozm * 1.28)
    max_lin = max(1, int(H * wys_max / lh))
    przes = 0
    if len(linie) > max_lin:
        if scroll: przes = len(linie) - max_lin
        linie = linie[-max_lin:] if scroll else linie[:max_lin]
    bw = max(int(max(d.textlength(l, font=font) for l in linie)) + 44, int(W * 0.08),
             int(d.textlength(imie, font=F(H * 0.026))) + 44 if imie else 0)   # imię mieści się w dymku
    bh = len(linie) * lh + 30 + (int(H * 0.034) if imie else 0)
    bw, bh = int(bw * s), int(bh * s)
    if bw < 10 or bh < 10: return
    x0 = int(cx - bw / 2 + kierunek * bw * 0.25); y1 = int(cy_top - H * 0.03); y0 = y1 - bh
    x0 = max(10, min(W - bw - 10, x0)); y0 = max(int(H * gora) + 10, y0); y1 = y0 + bh
    cien = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dc = ImageDraw.Draw(cien)
    dc.rounded_rectangle((x0 + 4, y0 + 6, x0 + bw + 4, y1 + 6), radius=int(22 * s), fill=(0, 0, 0, 90))
    img.alpha_composite(cien.filter(ImageFilter.GaussianBlur(6)))
    d.rounded_rectangle((x0, y0, x0 + bw, y1), radius=int(22 * s), fill=(255, 255, 255, 250), outline=kolor_ramki, width=max(2, int(4 * s)))
    tx = max(x0 + 24, min(x0 + bw - 24, cx))
    d.polygon([(tx - 14, y1 - 2), (tx + 14, y1 - 2), (cx, min(H - 5, cy_top - 4))], fill=(255, 255, 255, 250))
    d.line([(tx - 14, y1), (cx, min(H - 5, cy_top - 4)), (tx + 14, y1)], fill=kolor_ramki, width=max(2, int(3 * s)))
    if s < 0.98: return
    yy = y0 + 14
    if imie:
        d.text((x0 + 20, yy), imie, font=F(H * 0.026), fill=kolor_ramki); yy += int(H * 0.034)
    for l in linie:
        d.text((x0 + 22, yy), l, font=font, fill=(25, 25, 30)); yy += lh


def karta(d, W, H, l1, l2, t, t_kon, yc=0.45, r2=0.045, kol2=(255, 255, 255)):
    """Plansza tytułowa: pasek przez środek kadru."""
    a = min(pop(t, 0.3), max(0.0, min(1.0, (t_kon - t) / 0.25)))
    if a <= 0: return
    hb = int(H * 0.26 * a)
    yc = int(H * yc)
    d.rectangle((0, yc - hb // 2, W, yc + hb // 2), fill=(15, 12, 10, 215))
    if a > 0.95:
        r1 = 0.075   # tytuł zawsze mieści się w kadrze (margines 6% z każdej strony)
        while d.textlength(l1, font=F(H * r1)) > W * 0.88 and r1 > 0.03: r1 -= 0.002
        while d.textlength(l2, font=F(H * r2, r2 > 0.05)) > W * 0.88 and r2 > 0.02: r2 -= 0.002
        f1, f2 = F(H * r1), F(H * r2, r2 > 0.05)
        w1 = d.textlength(l1, font=f1); d.text(((W - w1) / 2, yc - H * 0.095), l1, font=f1, fill=(255, 214, 90))
        w2 = d.textlength(l2, font=f2); d.text(((W - w2) / 2, yc + H * 0.005), l2, font=f2, fill=kol2)


def tablica(d, W, H, lewa, prawa, wynik, runda, t, pion=False):
    s = ease(t / 0.3)
    if s <= 0: return
    bw, bh = int(W * (0.62 if pion else 0.46)), int(H * (0.065 if pion else 0.1))
    x0 = (W - bw) // 2; y0 = int(-bh + (bh + H * 0.03) * s)
    d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=16, fill=(20, 18, 16, 230))
    third = bw // 3
    d.rounded_rectangle((x0 + 6, y0 + 6, x0 + third, y0 + bh - 6), radius=12, fill=(212, 33, 61))
    d.rounded_rectangle((x0 + 2 * third, y0 + 6, x0 + bw - 6, y0 + bh - 6), radius=12, fill=(240, 240, 240))
    fs = F(bh * 0.38)
    for txt, xc, col in ((lewa, x0 + third / 2 + 3, (255, 255, 255)), (prawa, x0 + 2.5 * third - 3, (200, 20, 40))):
        w = d.textlength(txt, font=fs); d.text((xc - w / 2, y0 + bh * 0.22), txt, font=fs, fill=col)
    fw = F(bh * 0.5); w = d.textlength(wynik, font=fw); d.text((x0 + bw / 2 - w / 2, y0 + bh * 0.12), wynik, font=fw, fill=(255, 255, 255))
    if runda:
        fr = F(H * 0.024, False); w = d.textlength(runda, font=fr)
        d.rounded_rectangle((W / 2 - w / 2 - 14, y0 + bh + 4, W / 2 + w / 2 + 14, y0 + bh + 4 + H * 0.038), radius=10, fill=(255, 214, 90))
        d.text((W / 2 - w / 2, y0 + bh + 6), runda, font=fr, fill=(30, 25, 20))


def napis(d, W, H, tekst, t, t_kon, y=0.86, rozm=0.05, kolor=(255, 255, 255), tlo=(0, 0, 0, 170)):
    a = min(pop(t, 0.2), max(0.0, min(1.0, (t_kon - t) / 0.2)))
    if a <= 0: return
    f = F(H * rozm)   # stała wielkość: zmiana rozmiaru przy znikaniu przełamywała linie (skok)
    linie = zawin(d, tekst, f, W * 0.88)
    tlo = tlo[:3] + (int(tlo[3] * a),); kolor = tuple(kolor[:3]) + (int(255 * a),)
    lh = int(H * rozm * 1.25); yy = int(H * y - lh * len(linie) / 2)
    for l in linie:
        w = d.textlength(l, font=f)
        d.rounded_rectangle((W / 2 - w / 2 - 18, yy - 6, W / 2 + w / 2 + 18, yy + lh + 2), radius=14, fill=tlo)
        d.text((W / 2 - w / 2, yy - 2), l, font=f, fill=kolor); yy += lh + 10


def chip(d, W, H, cx, cy, tekst, kolor, t):
    s = pop(t)
    if s <= 0: return
    f = F(H * 0.03 * s)
    w = d.textlength(tekst, font=f); h = H * 0.045 * s
    d.rounded_rectangle((cx - w / 2 - 14, cy, cx + w / 2 + 14, cy + h), radius=12, fill=kolor + (235,))
    d.text((cx - w / 2, cy + h * 0.08), tekst, font=f, fill=(255, 255, 255))


# ---------------- scenariusze nakładek: lista (t0, t1, typ, parametry); czasy w sekundach
def scen_runda():
    return [
        (0.0, 2.6, 'karta', dict(l1='AI SĄDZI: POLSKA vs JAPONIA', l2='Runda 1: Pociągi')),
        (2.6, 30, 'tablica', dict(lewa='POLSKA', prawa='JAPONIA', wyniki=[(0, '0 : 0'), (18.4, '0 : 1'), (18.8, '0 : 2'), (19.2, '0 : 3'), (19.6, '1 : 3')], runda='Shinkansen czy PKP?')),
        (4.4, 9.8, 'dymek', dict(kto='gpt', tekst=GPT_ESEJ * 2, scroll=True, maxw=0.36, wys_max=0.33)),
        (10.4, 13.9, 'dymek', dict(kto='claude', tekst='Przepraszam, nie chcę nikogo urazić… Oba pociągi są wspaniałe na swój sposób. Czy mogę nie głosować?', maxw=0.32)),
        (14.4, 16.1, 'dymek', dict(kto='gemini', tekst='Sprawdziłem 4 812 źródeł. Shinkansen spóźnia się średnio 54 sekundy rocznie.', maxw=0.3)),
        (16.3, 17.6, 'dymek', dict(kto='kimi', tekst='Shinkansen. Następne pytanie.', maxw=0.22)),
        (18.4, 21.0, 'chip', dict(kto='gemini', tekst='JAPONIA', kolor=(60, 60, 70))),
        (18.8, 21.0, 'chip', dict(kto='gpt', tekst='JAPONIA', kolor=(60, 60, 70))),
        (19.2, 21.0, 'chip', dict(kto='kimi', tekst='JAPONIA', kolor=(60, 60, 70))),
        (19.6, 21.0, 'chip', dict(kto='claude', tekst='POLSKA?', kolor=(212, 33, 61))),
        (20.6, 22.0, 'napis', dict(tekst='A Basal?', y=0.88)),
        (25.6, 28.4, 'napis', dict(tekst='Basal nie uznaje wyniku.', y=0.88)),
        (28.4, 30.0, 'napis', dict(tekst='Runda 2: Żabka czy konbini →', y=0.88, kolor=(255, 214, 90))),
    ]


def scen_short():
    ev = [(0.0, 27.0, 'napis', dict(tekst='Babcia pyta. Tylko jedno AI przeżyje.', y=0.1, rozm=0.034, tlo=(212, 33, 61, 230)))]
    pyt = ['„Jesteś głodny?”', '„Dokładkę?”', '„Jeszcze jednego pierożka?”']
    gpt = ['Dziękuję za troskę! Jako model językowy nie odczuwam głodu, jednak doceniam gest. Warto pamiętać o zbilansowanej diecie, która… ' * 3,
           'To bardzo miłe! Jednak z punktu widzenia dietetyki trzecia porcja przekracza zalecane dzienne spożycie kalorii o 340%, więc… ' * 3,
           'Rozumiem, że to wyraz miłości, ale muszę odmówić. Zgodnie z wytycznymi WHO oraz moimi zasadami bezpieczeństwa… ' * 3]
    for q in range(3):
        t = q * 9.0
        ev.append((t + 0.2, t + 3.0, 'napis', dict(tekst='Babcia: ' + pyt[q], y=0.3, rozm=0.042, tlo=(40, 30, 25, 220))))
        ev.append((t + 3.2, t + 6.6, 'dymek', dict(kto='gpt', tekst=gpt[q], scroll=True, maxw=0.62, wys_max=0.3, rozm=0.024)))
        ev.append((t + 6.3, t + 6.8, 'napis', dict(tekst='BABCIA OBRAŻONA', y=0.7, rozm=0.04, tlo=(160, 20, 30, 230))))
    ev.append((25.6, 27.0, 'napis', dict(tekst='Babcia: „To nie było pytanie.”', y=0.7, rozm=0.04, tlo=(40, 30, 25, 230))))
    return ev


def scen_japonia():
    return [
        (0.0, 3.0, 'karta', dict(l1='POLSKIE AI W JAPONII', l2='Odcinek 1: Restauracja')),
        (5.0, 8.0, 'dymek', dict(kto='kimi', tekst='Omakase dla trzech. I herbatę.', maxw=0.26)),
        (8.8, 13.8, 'dymek', dict(kto='gpt', tekst='Menu zawiera 47 pozycji. Przeanalizujmy każdą z nich pod kątem wartości odżywczych, historii i zrównoważonego rybołówstwa. Pozycja 1: maguro. Maguro to… ' * 3, scroll=True, maxw=0.36, wys_max=0.33)),
        (14.7, 16.4, 'napis', dict(tekst='Surowa ryba.', y=0.88)),
        (20.7, 23.0, 'dymek', dict(kto='gpt', tekst='Może… pierogi?', maxw=0.2)),
        (25.0, 27.0, 'napis', dict(tekst='Basal: problem rozwiązany.', y=0.88)),
        (27.2, 29.6, 'dymek', dict(kto='kimi', tekst='To sushi zostaje dla mnie.', maxw=0.24)),
    ]


def scen_s01():
    """Short 01 „Czy kebab to polskie danie narodowe?”. Dymki startują z głosem, słowa pojawiają się, gdy padają
    (czasy słów z shorty/01-pierwszy/czasy.json + start głosu z plan-dzwieku.json)."""
    fol = os.path.join(DIR, '..', 'shorty', '01-pierwszy')
    cz = json.load(open(os.path.join(fol, 'czasy.json'), encoding='utf-8'))
    pl = {os.path.splitext(os.path.basename(g['plik']))[0]: g['t'] for g in json.load(open(os.path.join(fol, 'plan-dzwieku.json'), encoding='utf-8'))['glosy']}
    tx = {q['id']: q['tekst'] for q in json.load(open(os.path.join(fol, 'glosy.json'), encoding='utf-8'))['kwestie']}
    d = dict(maxw=0.78, rozm=0.03, wys_max=0.3, gora=0.03)

    def mow(gid, kto, koniec, od=0.0):   # od = cięcie na mówiącego: dymek nie wchodzi wcześniej
        sl = [pl[gid] + w[0] for w in cz[gid]['slowa']]
        assert len(sl) == len(tx[gid].split()), gid
        return (max(sl[0] - 0.08, od), koniec, 'dymek', dict(kto=kto, tekst=tx[gid], slowa=sl, **d))
    return [
        (0.0, 1.5, 'karta', dict(l1='Czy kebab to', l2='polskie danie narodowe?', yc=0.2)),
        mow('01-gpt', 'gpt', 7.3, 1.5),
        mow('02-claude', 'claude', 11.55, 7.5),
        mow('03-gemini', 'gemini', 15.05, 11.8),   # bez listy dań: nie pada w nagraniu (napis = mowa)
        mow('04-kimi', 'kimi', 16.85, 15.1),
        (19.55, 21.0, 'napis', dict(tekst='NIE', y=0.8, rozm=0.042, tlo=(20, 20, 24, 225))),
        mow('06-gpt', 'gpt', 23.05),
    ]


def sprawdz_ciecia(poz, ev):
    """Nakładka nie może zaczynać się ani kończyć tuż po cięciu (mignięcie na nowym ujęciu przez kilka klatek).
    Cięcia z pozycji kamery (`_kam`, zapisuje film.py). Błąd zatrzymuje składanie filmu."""
    import math as _m
    kl = sorted(poz['klatki'], key=int); kam = [poz['klatki'][k].get('_kam') for k in kl]
    if any(k is None for k in kam): return
    fps = poz['fps']; ciecia = [i / fps for i in range(1, len(kam)) if _m.dist(kam[i][:3], kam[i - 1][:3]) > 0.8]
    gr = [0.0] + ciecia + [len(kam) / fps]   # ujęcia; nakładka widoczna w ujęciu krócej niż 0,3 s = mignięcie
    bledy = [f'{typ} {t0:.2f}–{t1:.2f} s: w ujęciu {u0:.2f}–{u1:.2f} s widać ją tylko {min(t1, u1) - max(t0, u0):.2f} s'
             for (t0, t1, typ, a) in ev if typ != 'karta' for u0, u1 in zip(gr, gr[1:]) if 0.02 < min(t1, u1) - max(t0, u0) < 0.3]
    if bledy: sys.exit('KONTROLA NAKŁADEK: nakładka miga przy cięciu (wyrównaj do cięcia albo odsuń o ≥0,3 s):' + chr(10) + chr(10).join(bledy))
    print('KONTROLA NAKŁADEK: OK', len(ciecia), 'cięć')



def _mowca(fol, d):
    """mow(gid, kto, koniec, od) dla shorta z folderu `fol`: czasy słów z czasy.json + start głosu z plan-dzwieku.json.
    Gdy Whisper liczy słowa inaczej niż tekst (liczby: „sześćdziesiąt procent” -> „60%”), słowa tekstu rozkładamy
    na czas mowy według liczby znaków (pierwsze słowo z pierwszym słowem nagrania, ostatnie z ostatnim)."""
    cz = json.load(open(os.path.join(fol, 'czasy.json'), encoding='utf-8'))
    pl = {os.path.splitext(os.path.basename(g['plik']))[0]: g['t'] for g in json.load(open(os.path.join(fol, 'plan-dzwieku.json'), encoding='utf-8'))['glosy']}
    tx = {q['id']: q['tekst'] for q in json.load(open(os.path.join(fol, 'glosy.json'), encoding='utf-8'))['kwestie']}

    def mow(gid, kto, koniec, od=0.0):
        w = cz[gid]['slowa']; sl = [pl[gid] + x[0] for x in w]; slowa_tx = tx[gid].split()
        if len(sl) != len(slowa_tx):
            t0, t1 = sl[0], pl[gid] + w[-1][0]
            dl = [len(x) + 1 for x in slowa_tx]; cum = [sum(dl[:i]) for i in range(len(dl))]; n = max(cum[-1], 1)
            sl = [round(t0 + (t1 - t0) * c / n, 3) for c in cum]
        assert pl[gid] + cz[gid]['koniec'] <= koniec + 0.05, f'{gid}: mowa dłuższa niż dymek'
        return (max(sl[0] - 0.08, od), koniec, 'dymek', dict(kto=kto, tekst=tx[gid], slowa=sl, **d))
    return mow


def scen_s02():
    """Short 02 „Czy PKP jest szybsze niż japoński Shinkansen?” (japońska ulica). Cięcia: film.py s02()."""
    mow = _mowca(os.path.join(DIR, '..', 'shorty', '02-pkp'), dict(maxw=0.78, rozm=0.03, wys_max=0.3, gora=0.03))
    return [
        (0.0, 1.5, 'karta', dict(l1='Czy PKP jest szybsze', l2='niż japoński Shinkansen?', yc=0.2)),
        mow('01-gpt', 'gpt', 7.65, 1.5),
        mow('02-claude', 'claude', 13.15, 7.7),
        mow('03-gemini', 'gemini', 18.75, 13.2),
        mow('04-kimi', 'kimi', 21.05, 18.8),
        (23.45, 24.6, 'napis', dict(tekst='NIE', y=0.8, rozm=0.042, tlo=(20, 20, 24, 225))),
        mow('06-claude', 'claude', 26.0, 24.6),
    ]


def scen_s03():
    """Short 03 „Czy Książulo jest najważniejszym krytykiem kulinarnym w Polsce?” (bar z lampionem). Cięcia: film.py s03()."""
    mow = _mowca(os.path.join(DIR, '..', 'shorty', '03-ksiazulo'), dict(maxw=0.78, rozm=0.03, wys_max=0.3, gora=0.03))
    return [
        (0.0, 1.5, 'karta', dict(l1='Czy Książulo jest najważniejszym', l2='krytykiem kulinarnym w Polsce?', yc=0.2)),
        mow('01-gpt', 'gpt', 8.05, 1.5),
        mow('02-claude', 'claude', 13.55, 8.1),
        mow('03-gemini', 'gemini', 18.15, 13.6),
        mow('04-kimi', 'kimi', 20.25, 18.2),
        (22.65, 23.8, 'napis', dict(tekst='NIE', y=0.8, rozm=0.042, tlo=(20, 20, 24, 225))),
        mow('06-gpt', 'gpt', 26.0, 23.8),
    ]


def scen_auto(folder):
    """Short z planu liczonego z nagrań (plan_shorta.py): karta, dymki kwestii, napis Basala, dymek puenty."""
    import plan_shorta
    fol = os.path.join(DIR, '..', 'shorty', folder); PL = plan_shorta.plan(fol); cfg = PL['cfg']
    mow = _mowca(fol, dict(maxw=0.78, rozm=0.03, wys_max=0.3, gora=0.03))
    ev = [(0.0, plan_shorta.KARTA, 'karta', dict(l1=cfg['karta'][0], l2=cfg['karta'][1], yc=0.2))]
    ev += [mow(gid, kto, kon, od) for gid, kto, od, kon in PL['dymki']]
    ev.append((PL['t_napis'], PL['t_basal'] + plan_shorta.BASAL, 'napis', dict(tekst=cfg['basal'], y=0.8, rozm=0.042, tlo=(20, 20, 24, 225))))
    return ev

SCEN = {'runda': scen_runda, 'short': scen_short, 'japonia': scen_japonia, 's01': scen_s01, 's02': scen_s02, 's03': scen_s03, 's04': lambda: scen_auto('04-kebab'), 's05': lambda: scen_auto('05-pizza')}


def main():
    base = os.path.join(DIR, 'filmy', NAZWA)
    poz = json.load(open(os.path.join(base, 'pozycje.json')))
    W, H, fps = poz['w'], poz['h'], poz['fps']
    sprawdz_ciecia(poz, SCEN[NAZWA]())
    klatki = sorted(f for f in os.listdir(os.path.join(base, 'klatki')) if f.endswith('.png'))
    ev = SCEN[NAZWA]()
    podglad = os.environ.get('PODGLAD')   # np. PODGLAD=5,12,19 -> PNG z nakładką w tych sekundach (tło: ostatnia gotowa klatka)
    if podglad:
        for sek in map(float, podglad.split(',')):
            f = int(sek * fps) + 1
            plik = f'f{f:04d}.png' if f'f{f:04d}.png' in klatki else (klatki[-1] if klatki else None)
            img = nakladka(base, plik, f, sek, poz, W, H, ev)
            img.convert('RGB').save(os.path.join(DIR, 'filmy', f'podglad-{NAZWA}-{sek:g}.png'))
        return
    out = os.path.join(DIR, 'filmy', f'{NAZWA}.mp4')
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
                          '-c:v', 'h264_amf', '-b:v', '12M', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for plik in klatki:
        f = int(plik[1:5]); t = (f - 1) / fps
        p.stdin.write(nakladka(base, plik, f, t, poz, W, H, ev).convert('RGB').tobytes())
    p.stdin.close(); p.wait()
    print('OK', out)


def nakladka(base, plik, f, t, poz, W, H, ev):
    if True:
        img = Image.open(os.path.join(base, 'klatki', plik)).convert('RGBA') if plik else Image.new('RGBA', (W, H), (90, 80, 70, 255))
        warstwa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(warstwa)
        kp = poz['klatki'].get(str(f), {})
        for (t0, t1, typ, a) in ev:
            if not (t0 <= t <= t1): continue
            lt = t - t0
            if typ == 'karta': karta(d, W, H, a['l1'], a['l2'], lt, t1 - t0, **{k: v for k, v in a.items() if k not in ('l1', 'l2')})
            elif typ == 'tablica':
                wynik = [w for (tt, w) in a['wyniki'] if t >= tt][-1]
                tablica(d, W, H, a['lewa'], a['prawa'], wynik, a.get('runda'), lt, pion=H > W)
            elif typ == 'napis': napis(d, W, H, a['tekst'], lt, t1 - t0, a.get('y', 0.86), a.get('rozm', 0.05), a.get('kolor', (255, 255, 255)), a.get('tlo', (0, 0, 0, 170)))
            elif typ in ('dymek', 'chip'):
                k = a['kto']
                if k not in kp: continue
                cx, ytop, ybot = kp[k][0] * W, kp[k][1] * H, kp[k][2] * H
                if not (0.0 <= kp[k][0] <= 1.0):   # mówiący poza kadrem (ujęcie reakcji): dymek zostaje przy krawędzi od jego strony
                    if typ != 'dymek' or not a.get('slowa'): continue
                    cx = W * (0.14 if kp[k][0] < 0 else 0.86); ytop = H * 0.4
                if typ == 'dymek':
                    dymek(warstwa, d, cx, ytop, a['tekst'], lt, W, H, KOLOR[k], IMIE[k], typ=True, maxw=a.get('maxw', 0.34),
                          rozm=a.get('rozm', 0.03), wys_max=a.get('wys_max', 0.42), scroll=a.get('scroll', False),
                          odkryj=[c - t0 for c in a['slowa']] if a.get('slowa') else None, gora=a.get('gora', 0.0))
                else:
                    chip(d, W, H, cx, ybot + H * 0.01, a['tekst'], a['kolor'], lt)
        img.alpha_composite(warstwa)
        return img


if __name__ == '__main__':
    main()
