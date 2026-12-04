"""Timeline całego filmu (timeline.html). Czyta (tylko do odczytu) ../04-scenariusz/sceny.json,
../04-scenariusz/scenariusz.md i ../02-research/materialy.json. Można uruchamiać wielokrotnie (bierze najnowsze obrazy i klipy).
Długości są zmierzone: ffprobe glos/NN.mp3 + pole czas cytatów (brak czas = 2,5 s).
Strona (proces v8, v9): kąt filmu, wątpliwości (pole `watpliwosc`: wybór kliknięciem + uwaga), idea filmu: rozdział → punkty
(idea + uwaga) → zwinięte „Obrazy i tekst”. Dodatkowo oryginaly.json (id materiału → plik) dla serwer.py (/oryginal/<id>)."""
import base64, html, io, json, os, re, subprocess, sys
from pathlib import Path
for _parent in Path(__file__).resolve().parents:
    _narzedzia = _parent if _parent.name == "narzedzia-wideo" else _parent / "narzedzia-wideo"
    if (_narzedzia / "film_ustawienia.py").is_file():
        sys.path.insert(0, str(_narzedzia))
        break
from film_ustawienia import wczytaj
from katalog_4a import katalog
USTAWIENIA, args = wczytaj(sys.argv[1:])
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
sys.stdout.reconfigure(encoding="utf-8")
FILM = USTAWIENIA["folder_filmu"]
H = FILM / "05-timeline"
BOHATER = html.escape(USTAWIENIA["bohater"])
KLUCZ = USTAWIENIA.get("klucz_timeline", f"{FILM.parent.name}-timeline-wybory")
GLOS = os.path.join(H, "glos")
dane = json.load(open(os.path.join(FILM, "04-scenariusz", "sceny.json"), encoding="utf-8"))
sceny = dane["sceny"]
punkty = dane["punkty"]
mat = {i["id"]: i for i in katalog(json.load(open(os.path.join(FILM, "02-research", "materialy.json"), encoding="utf-8")))}
DOMYSLNY_CZAS = 2.5
KLIPY = True  # False = szare karty cytatów z linkiem; pliki w klipy/ zostają w obu trybach
ROOT_REAL = os.path.realpath(os.path.join(FILM, ".."))  # serwer podaje oryginały tylko z katalogu projektu
ORYG = {}  # id materiału -> ścieżka oryginału względem ROOT_REAL (do oryginaly.json)
BEZ_OBRAZU = []  # numery scen ze zdjęciem, którego nie ma w pliku

def kat_filmu():
    t = open(os.path.join(FILM, "04-scenariusz", "scenariusz.md"), encoding="utf-8").read()
    m = re.search(r"## Kąt opowieści\s+(.+?)\n\s*\n", t, re.S)
    zd = re.split(r"(?<=[.!?])\s+(?=[A-ZŁŚŻŹĆ])", m.group(1).strip()) if m else []
    return " ".join(zd[:1])

def jpeg(im, w):
    im = im.convert("RGB")
    im.thumbnail((w, w))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=70)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()

def miniatura(path, w=360, crop=None):
    im = Image.open(path)
    if crop:
        if all(isinstance(v, float) or v <= 1 for v in crop):
            crop = (int(crop[0] * im.width), int(crop[1] * im.height), int(crop[2] * im.width), int(crop[3] * im.height))
        im = im.crop(crop)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[3])
        im = bg
    return jpeg(im, w)

def obraz(mid, maly=False, wycinek=None):
    """(src | 'styl1' | None, podpis, odznaka) dla materiału. None = brak pliku z obrazem."""
    if mid == "ilustracja":
        return "styl1", "ilustracja", "ilustracja"
    if mid in ("plansza", "mapa"):  # robione w produkcji: plansza z datą/liczbą, mapa z przybliżeniem
        return "styl1", mid, mid
    i = mat[mid]
    autor = (i.get("autor") or "autor nieznany").replace("fotograf niewskazany", "autor nieznany").replace("fotograf niepodany", "autor nieznany")
    link = f' · <a href="{html.escape(i["url"])}" target="_blank">źródło</a>' if i.get("url") else ""
    jak = i.get("jakosc") or "brak"
    plik = os.path.join(FILM, i["plik"]) if i.get("plik") else None
    src = None
    edit_mp4 = os.path.join(FILM, "05-timeline", "edity", f"{mid}.mp4")
    if (not plik or not os.path.isfile(plik) or plik.endswith(".mp4")) and os.path.isfile(edit_mp4):  # edit TikTok: klatka z 1. sekundy (Kubica)
        klatka = os.path.join(FILM, "05-timeline", "edity", f"{mid}.jpg")
        if not os.path.isfile(klatka):
            import subprocess
            vf = (i.get("przyciecie") or "").strip() or "null"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1", "-i", edit_mp4, "-vf", vf, "-frames:v", "1", klatka])
        plik = klatka if os.path.isfile(klatka) else None
        if plik:
            ORYG[mid] = os.path.relpath(os.path.realpath(edit_mp4), ROOT_REAL).replace(os.sep, "/")
    if plik and os.path.isfile(plik):
        try:
            src = miniatura(plik, 240 if maly else 360, crop=wycinek)
            ORYG[mid] = os.path.relpath(os.path.realpath(plik), ROOT_REAL).replace(os.sep, "/")
        except Exception:
            src = None
    roz = f' · {i["wymiary"].replace("x", "×")}' if src and i.get("wymiary") else ""
    if src is None:
        jak = "brak"
        roz = ""
    pod = f'{html.escape(autor)}{roz}{link}'
    return src, pod, jak

def opis_ilustracji(t):
    t = re.sub(r"^Ilustracja w stylu 1:\s*", "", (t or "").strip())
    return (t[:1].upper() + t[1:]) if t else "ilustracja"

def pic(src, tekst=""):
    """Obrazek: zdjęcie, ilustracja (karta z opisem) albo szara karta z podpisem (cytat bez klipu, brak pliku)."""
    if src is None:
        return f'<div class="ph szara"><span>{html.escape(tekst)}</span></div>'
    if src == "styl1":
        return f'<div class="ph ilu"><span class="it">{html.escape(opis_ilustracji(tekst))}</span></div>'
    return f'<img class="ph" src="{src}" alt="">'

LUPA = '<button type="button" class="lupa" aria-label="Powiększ"><svg class="ic" aria-hidden="true"><use href="#ico-lupa"/></svg></button>'

def im(inner, lupa=True):
    return f'<div class="im">{inner}{LUPA if lupa else ""}</div>'

def wy_attr(s):
    w = s.get("wycinek")
    return f' data-wycinek="{",".join(str(v) for v in w)}"' if w and all(0 <= v <= 1 for v in w) else ""

def audio_uri(nr):
    p = os.path.join(GLOS, f"{nr}.mp3")
    if not os.path.exists(p):
        return None
    return f"glos/{nr}.mp3"  # serwer.py podaje plik (Range); strona zostaje mała

def mp3_sek(nr):
    p = os.path.join(GLOS, f"{nr}.mp3")
    if not os.path.exists(p):
        return None
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())

def zrodlo_wideo(s):
    if s.get("zrodlo"):
        return s["zrodlo"]
    return "źródło wideo"

def czas_cytatu(s):
    return float(s["czas"]) if s.get("czas") is not None else DOMYSLNY_CZAS

def mmss(x):
    m, s = divmod(round(x), 60)
    return f"{m}:{s:02d}"

def nazwa(k):
    return k if k in ("Prolog", "Hook") else f"Rozdział {k}"

# --- zmierzone długości ---
czas_sceny, brak = {}, []
for s in sceny:
    sek = 0.0
    m = mp3_sek(s["nr"])
    if s.get("tekst") and m is None:
        brak.append(f'{s["nr"]}: brak mp3')
    if m:
        sek += m
    if s["mat"] == "wideo":
        if s.get("czas") is None:
            brak.append(f'{s["nr"]}: cytat bez czas (2,5 s)')
        sek += czas_cytatu(s)
    elif not s.get("tekst") and s.get("glos") == "obraz":
        sek += float(s.get("czas") or 2.5)  # edit fana bez głosu
    elif not s.get("tekst"):
        brak.append(f'{s["nr"]}: scena bez tekstu i bez klipu')
    czas_sceny[s["nr"]] = sek
total = sum(czas_sceny.values())

# --- struktura: rozdział → punkt → sceny (kolejność jak w pliku) ---
sceny_punktu = {}
for s in sceny:
    sceny_punktu.setdefault(s["punkt"], []).append(s)
ids_punktow = [p["id"] for p in punkty]
assert set(sceny_punktu) <= set(ids_punktow), f"scena z punktem spoza listy: {set(sceny_punktu) - set(ids_punktow)}"
kolejnosc = [s["nr"] for pid in ids_punktow for s in sceny_punktu.get(pid, [])]
assert kolejnosc == [s["nr"] for s in sceny], "punkty nie układają się w kolejności scen z pliku"
plan_klucze = [p[0] for p in dane["plan"]]
assert {p["rozdzial"] for p in punkty} <= set(plan_klucze), "rozdział spoza planu"

def karta(s, tryb="plain"):
    """plain: scena w punkcie, sam obraz wybrany przez AI (bez wyboru i uwagi); wat: karta wątpliwości z wyborem i uwagą."""
    nr = s["nr"]
    ty = ' <span class="ty">Ty</span>' if s.get("glos") == "gospodarz" else ""
    if tryb == "plain" and s.get("alt"):
        s = {**s, "alt": ""}
    if s["mat"] == "wideo":
        zr = zrodlo_wideo(s)
        klip = KLIPY and os.path.exists(os.path.join(H, "klipy", f"{nr}.mp4"))
        if klip:
            odz = "wideo"
            main_pic = f'<video id="v{nr}" class="ph" src="klipy/{nr}.mp4" preload="metadata" playsinline></video>'
        else:
            odz = "cytat"
            main_pic = pic(None, "„" + s["cytat"] + "” · " + zr)
        tekst = f'<p class="cytat">{html.escape(s["cytat"])}</p>'
        pod = f'{html.escape(zr)} · <a href="{html.escape(s["wideo"])}" target="_blank">moment w nagraniu</a>'
        op = ""
    else:
        klip = False
        src, pod, odz = obraz(s["mat"], wycinek=s.get("wycinek"))
        if src is None:
            BEZ_OBRAZU.append(nr)
            main_pic = pic(None, "brak obrazu: " + (s.get("opis") or (mat[s["mat"]].get("opis") if s["mat"] in mat else "") or s["mat"]))
        else:
            main_pic = pic(src, s.get("opis"))
        tekst = f'<p class="tekst">{html.escape(s["tekst"])}</p>'
        op = "" if s["mat"] == "ilustracja" else (f'<p class="opis">{html.escape(s["opis"])}</p>' if s.get("opis") else "")  # opis ilustracji jest na karcie
    uw = f'<p class="uw">{html.escape(s["uwaga"])}</p>' if s.get("uwaga") else ""
    fakt = f' · fakt: {html.escape(s["fakt"])}' if s.get("fakt") else ""
    doc = " doc" if odz in ("dokument", "logo") else ""
    au = audio_uri(nr)
    ms = int(round(czas_sceny[nr] * 1000))
    media = f"a{nr}" if au else (f"v{nr}" if odz == "wideo" else "")
    da = f' data-m="{media}"' if media else ""
    play = f'<button type="button" class="play" data-nr="{nr}"{da} data-ms="{ms}" aria-label="Odtwórz scenę {nr}">▶</button>'
    audio = f'<audio id="a{nr}" src="{au}" preload="none"></audio>' if au else ""
    nota = (f'<div class="nota"><button type="button" class="nb" aria-expanded="false">Uwaga</button>'
            f'<textarea rows="2" maxlength="2000" hidden aria-label="Uwaga do sceny {nr}" placeholder="uwaga do sceny {nr}"></textarea></div>')
    pd = ""
    if s.get("postac"):
        pd += f'<p class="pd"><b>postać</b> {html.escape(s["postac"])}</p>'
    if s.get("dymek"):
        pd += f'<p class="pd"><b>dymek</b> „{html.escape(s["dymek"])}”</p>'
    if s.get("alt"):
        a_src, a_pod, a_odz = obraz(s["alt"])
        lab = "zamiennik" if odz in ("słabe", "ilustracja", "brak") or s["mat"] == "ilustracja" else "druga opcja"
        if s["alt"] == "ilustracja":
            a_pod = ""  # opis_alt jest na karcie ilustracji
        if s.get("alt_uwaga"):
            a_pod = f'<span class="uw">{html.escape(s["alt_uwaga"])}</span>' + (f"<br>{a_pod}" if a_pod else "")
        cap_alt = f'<b>{lab}</b>' + (f"<br>{a_pod}" if a_pod else "")
        docA = " doc" if a_odz in ("dokument", "logo") else ""
        pics = (f'<div class="pics wybor" role="radiogroup" aria-label="Zdjęcie do sceny {nr}">'
                f'<figure class="wyb{doc}" data-w="glowne" data-id="{html.escape(s["mat"])}"{wy_attr(s)} role="radio" aria-checked="true" tabindex="0">{im(main_pic)}'
                f'<span class="o o-{odz}">{odz}</span><span class="tick">✓</span>'
                f'<figcaption><b>główne</b><br>{pod}</figcaption></figure>'
                f'<figure class="wyb{docA}" data-w="alt" data-id="{html.escape(s["alt"])}" role="radio" aria-checked="false" tabindex="0">{im(pic(a_src, s.get("opis_alt") or ("brak obrazu: " + (mat[s["alt"]].get("opis") or s["alt"]) if a_src is None else "")))}'
                f'<span class="o o-{a_odz}">{a_odz}</span><span class="tick">✓</span>'
                f'<figcaption>{cap_alt}</figcaption></figure></div>')
        cls = "sc ma-alt"
    else:
        if s["mat"] == "wideo":  # klip: bez powiększenia, z przyciskiem odtwarzania na klatce
            vp = f'<button type="button" class="play vp" data-nr="{nr}"{da} data-ms="{ms}" aria-label="Odtwórz cytat {nr}">▶</button>' if klip else ""
            pics = f'<div class="pics"><figure class="main{doc}"><div class="im">{main_pic}{vp}</div><span class="o o-{odz}">{odz}</span></figure></div>'
        else:
            pics = (f'<div class="pics"><figure class="main{doc}" data-id="{html.escape(s["mat"])}"{wy_attr(s)}>{im(main_pic)}'
                    f'<span class="o o-{odz}">{odz}</span></figure></div>')
        cls = "sc"
    src_line = f'<p class="src">{fakt[3:]}</p>' if (s.get("alt") and fakt) else (f'<p class="src">{pod}{fakt}</p>' if not s.get("alt") else "")
    if tryb == "wat":
        tx = s["cytat"] if s["mat"] == "wideo" else s["tekst"]
        karta_html = (f'<article id="w{nr}" data-nr="{nr}" data-k="{nr}" class="{cls}"><span class="nr">scena {nr}{ty} · {nazwa(s["rozdzial"])}</span>'
                      f'{pics}<p class="wt">„{html.escape(tx)}”</p>{pd}{nota}</article>')
    else:
        karta_html = f'<article id="s{nr}" data-nr="{nr}" class="{cls}"><span class="nr">{nr}{ty}</span>{pics}{pd}</article>'
    uw_w_tekscie = "" if s.get("alt") else uw  # przy wyborze uwaga autora jest pod obrazami
    wiersz = f'<li id="l{nr}"><div>{play}</div><div><span class="n">{nr}{ty}</span>{tekst}{op}{uw_w_tekscie}{src_line}{audio}</div></li>'
    return karta_html, wiersz

KARTY = {}
_kp = os.path.join(H, "karty", "karty.json")
if os.path.isfile(_kp):
    KARTY = {str(k["rozdzial"]): k for k in json.load(open(_kp, encoding="utf-8"))}

def ty_rozdzialu(k):
    """Kwestie gospodarza w rozdziale (v41): liczba i czas."""
    ss = [s for s in sceny if s["rozdzial"] == k and s.get("glos") == "gospodarz"]
    return f' <span class="ty">Ty {len(ss)} × · {mmss(sum(czas_sceny[s["nr"]] for s in ss))}</span>' if ss else ""

def karta_rozdzialu(k, tytul, sek_r):
    """Karta rozdziału: zdjęcie 16:9, tytuł, czas, 1–2 zdania, przycisk Uwaga (klucz R-<rozdział>)."""
    kk = KARTY.get(k, {})
    img = None
    i = mat.get(kk.get("zdjecie") or "")
    if i and i.get("plik") and os.path.isfile(os.path.join(FILM, i["plik"])):
        try:
            img = miniatura(os.path.join(FILM, i["plik"]), 480)
        except Exception:
            img = None
    foto = f'<img class="kf" src="{img}" alt="">' if img else '<div class="kf szara"></div>'
    kid = f"R-{k}"
    return (f'<div class="kk" data-k="{kid}">{foto}<div class="kt"><h3>{html.escape(nazwa(k))} · {html.escape(tytul)}</h3>'
            f'<span class="kc">{mmss(sek_r)}</span>{ty_rozdzialu(k)}</div>'
            + (f'<p class="kz">{html.escape(kk["zdanie"])}</p>' if kk.get("zdanie") else "")
            + f'<div class="nota"><button type="button" class="nb" aria-expanded="false">Uwaga</button>'
            f'<textarea rows="2" maxlength="2000" hidden aria-label="Uwaga do {html.escape(nazwa(k))}" placeholder="uwaga do rozdziału"></textarea></div></div>')

spis, czesci = [], []
liczba_punktow = 0
for p in dane["plan"]:
    k = p[0]
    pts = [pt for pt in punkty if pt["rozdzial"] == k and sceny_punktu.get(pt["id"])]
    if not pts:
        continue
    liczba_punktow += len(pts)
    sek_r = sum(czas_sceny[s["nr"]] for pt in pts for s in sceny_punktu[pt["id"]])
    n_scen = sum(len(sceny_punktu[pt["id"]]) for pt in pts)
    kot = "r" + k
    spis.append(f'<li><a href="#{kot}">{nazwa(k)}</a> · <b>{mmss(sek_r)}</b> · <span>{html.escape(p[1])}</span></li>')
    bloki = []
    for pt in pts:
        ss = sceny_punktu[pt["id"]]
        pary = [karta(s) for s in ss]
        sek_p = sum(czas_sceny[s["nr"]] for s in ss)
        pid = pt["id"]
        bloki.append(
            f'<section class="pt" id="{pid}" data-k="{pid}"><div class="ptr"><h3 class="idea"><span class="pid">{pid}</span>{html.escape(pt["idea"])}</h3>'
            f'<button type="button" class="nb" aria-expanded="false">Uwaga</button></div>'
            f'<textarea rows="2" maxlength="2000" hidden aria-label="Uwaga do punktu {pid}" placeholder="uwaga do punktu {pid}"></textarea>'
            f'<details class="obr"><summary>Obrazy i tekst <span>{len(ss)} scen · {mmss(sek_p)}</span></summary>'
            f'<div class="sceny">{"".join(a for a, _ in pary)}</div>'
            f'<ol class="lista">{"".join(b for _, b in pary)}</ol></details></section>')
    if KARTY:
        czesci.append(f'<div class="rc" id="{kot}">{karta_rozdzialu(k, p[1], sek_r)}<details class="szcz"><summary>Szczegóły <span>{len(pts)} punktów</span></summary>'
                      + "".join(bloki) + "</details></div>")
    else:
        czesci.append(f'<section class="rozdz" id="{kot}"><h2>{nazwa(k)} · {html.escape(p[1])} <span>{mmss(sek_r)} · {len(pts)} punktów</span></h2>'
                      + "".join(bloki) + "</section>")

watpliwe = [s for s in sceny if s.get("watpliwosc")]
assert len(watpliwe) <= 10, f"za dużo wątpliwości: {len(watpliwe)} (najwyżej 10)"
assert all(s.get("alt") for s in watpliwe), "każda wątpliwość potrzebuje drugiej opcji (alt)"
karty_wat = "".join(karta(s, "wat")[0] for s in watpliwe)

CSS = """
:root{--bg:#f7f6f2;--fg:#1c1b19;--mut:#6d6b65;--card:#fff;--line:#e3e1da;--acc:#2f9e44;--warn:#c2410c;--ill:#7c3aed;--cyt:#2563eb}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#141413;--fg:#ecebe6;--mut:#9b9a93;--card:#1e1e1c;--line:#33322e;--warn:#f0915c;--ill:#a78bfa;--cyt:#7aa7f0}}
:root[data-theme="dark"]{--bg:#141413;--fg:#ecebe6;--mut:#9b9a93;--card:#1e1e1c;--line:#33322e;--warn:#f0915c;--ill:#a78bfa;--cyt:#7aa7f0}
*{box-sizing:border-box} body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.45 system-ui,Segoe UI,sans-serif}
main{max-width:1080px;margin:0 auto;padding:18px 16px 60px}
h1{font-size:22px;margin:0 0 4px} .zakres{color:var(--mut);margin:0 0 10px} .kat{font-size:17px;margin:0 0 8px}
.all{background:var(--acc);color:#111;border:0;border-radius:8px;padding:9px 14px;font-weight:700;font-size:15px;cursor:pointer}
.spis{margin:12px 0 10px;padding-left:20px;font-size:14.5px} .spis span{color:var(--mut)}
details{margin:0 0 6px} summary{cursor:pointer;padding:10px 0;font-size:15px;border-bottom:1px solid var(--line)} summary span{color:var(--mut);font-size:13.5px}
h2{font-size:19px;margin:28px 0 6px;padding-bottom:6px;border-bottom:2px solid var(--line)} h2 span{color:var(--mut);font-size:14px;font-weight:400}
.wat .sceny{margin-top:10px} .wq{font-size:15px;font-weight:600;color:var(--warn);margin:2px 2px 8px} .wt{font-size:14px;font-style:italic;color:var(--mut);margin:6px 2px 0}
.pt{padding:10px 0;border-bottom:1px solid var(--line)} .ptr{display:flex;gap:10px;align-items:flex-start}
.idea{flex:1;font-size:18px;line-height:1.3;font-weight:650;margin:0}
.obr{margin:4px 0 0} .obr summary{font-size:13.5px;color:var(--mut);padding:4px 0;border-bottom:0} .obr .sceny{margin-top:6px}
.pid{font-size:12px;font-weight:600;color:var(--mut);margin-right:8px;white-space:nowrap}
.sceny{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:10px;align-items:start}
article.sc{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:8px;min-width:0;transition:box-shadow .2s} article.sc.ma-alt{grid-column:span 2}
article.gra{box-shadow:0 0 0 3px var(--acc)}
.nr{display:block;font-weight:700;color:var(--mut);font-size:13px;margin:0 0 4px 2px}
figure{margin:0;position:relative}
.ph{width:100%;height:auto;aspect-ratio:16/9;object-fit:cover;border-radius:8px;display:block;background:#888;background-size:cover;background-position:center}
.szara{background:#8a8880;color:#fff;display:flex;align-items:center;justify-content:center;text-align:center;padding:10px;font-size:14px;line-height:1.3}
.main.doc .ph,.wyb.doc .ph{object-fit:contain;background-color:#fff}
.o{font-size:11px;font-weight:700;padding:2px 6px;border-radius:5px;background:var(--line);color:var(--fg)}
.main .o,.wyb .o{position:absolute;left:6px;top:6px;background:rgba(0,0,0,.65);color:#fff}
.o-dobre{color:var(--acc)!important} .o-słabe{background:var(--warn)!important;color:#fff!important} .o-ilustracja{background:var(--ill)!important;color:#fff!important} .o-cytat{background:var(--cyt)!important;color:#fff!important} .o-wideo{background:var(--cyt)!important;color:#fff!important} video.ph{background:#000}
.ty{display:inline-block;background:#f59e0b;color:#111;font-size:11px;font-weight:700;padding:1px 6px;border-radius:5px;letter-spacing:0;vertical-align:1px}
.pd{font-size:13px;margin:6px 2px 0;color:var(--fg)} .pd b{color:var(--ill);font-size:11.5px;text-transform:uppercase;letter-spacing:.04em;margin-right:6px}
.sc>.uw{margin:6px 2px 0}
.uw{font-size:13px;color:var(--warn);margin:0 0 4px} .opis{font-size:13.5px;color:var(--mut);font-style:italic;margin:0 0 4px}
.tekst{font-size:17px;margin:0 0 6px} .cytat{font-size:17px;font-style:italic;margin:0 0 6px}
.src{font-size:12.5px;color:var(--mut);margin:0} a{color:inherit}
.lek{margin:10px 0 0} .lek summary{font-size:14px;color:var(--mut);padding:6px 0;border-bottom:0}
.lista{list-style:none;margin:2px 0 0;padding:0}
.lista li{display:grid;grid-template-columns:40px 1fr;gap:10px;padding:9px 6px;border-top:1px solid var(--line);border-radius:6px;transition:background .2s} .lista li.gra{background:rgba(47,158,68,.16)}
.lista .n{display:block;font-size:12px;font-weight:700;color:var(--mut)}
.play{width:36px;height:36px;border-radius:50%;border:0;background:var(--acc);color:#111;font-size:14px;cursor:pointer;padding:0}
.vp{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:46px;height:46px;opacity:.9}
.pics{display:flex;gap:8px;min-width:0}
.pasek{position:sticky;top:0;z-index:5;display:flex;flex-wrap:wrap;align-items:center;gap:6px 14px;background:var(--bg);border-bottom:1px solid var(--line);padding:8px 0;margin:0 0 6px;font-size:14.5px}
.pasek b{font-variant-numeric:tabular-nums} .pasek button{font:inherit;font-size:13.5px;background:var(--card);color:var(--fg);border:1px solid var(--line);border-radius:7px;padding:4px 10px;cursor:pointer}
#st{margin-left:auto;font-size:13px;color:var(--mut)} #st.ok{color:var(--acc)} #st.warn{color:var(--warn)}
.pics>figure{flex:1 1 0;min-width:0}
.wyb{cursor:pointer;border-radius:10px;padding:3px;border:3px solid transparent;outline:none;opacity:.62;transition:opacity .15s,border-color .15s}
.wyb:hover,.wyb:focus-visible{opacity:1} .wyb:focus-visible{border-color:var(--mut)}
.wyb[aria-checked=true]{opacity:1;border:3px dashed var(--mut)} .wyb[aria-checked=true].jest{border:3px solid var(--acc)}
.wyb figcaption{font-size:12px;color:var(--mut);padding:5px 2px 0} .wyb figcaption b{color:var(--fg);font-size:13px}
.tick{position:absolute;right:9px;top:9px;width:24px;height:24px;border-radius:50%;background:var(--mut);color:#fff;font-weight:700;display:none;align-items:center;justify-content:center;font-size:14px}
.wyb[aria-checked=true] .tick{display:flex;opacity:.55} .wyb[aria-checked=true].jest .tick{background:var(--acc);color:#111;opacity:1}
.nota{margin:8px 0 0} .nb{font:inherit;font-size:13px;background:none;color:var(--mut);border:1px solid var(--line);border-radius:7px;padding:2px 9px;cursor:pointer}
.nb.ma{color:#111;background:var(--acc);border-color:var(--acc)}
.nota textarea,.pt>textarea{display:block;width:100%;margin-top:6px;font:inherit;font-size:15px;color:var(--fg);background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:7px 9px;resize:vertical}
.nota textarea[hidden],.pt>textarea[hidden]{display:none} .ptr .nb{flex:none;margin-top:1px}
.im{position:relative} .main[data-id] .ph{cursor:zoom-in}
.ph.ilu{position:relative;display:flex;align-items:center;aspect-ratio:16/9;height:auto;padding:30px 10px 30px;background:var(--card);border:2px solid var(--ill);box-sizing:border-box}
.ilu .it{font-size:14.5px;line-height:1.35;font-weight:600;color:var(--fg)}
.lupa{position:absolute;right:6px;bottom:6px;width:32px;height:32px;padding:0;border:0;border-radius:50%;background:rgba(0,0,0,.62);color:#fff;display:flex;align-items:center;justify-content:center;cursor:zoom-in;opacity:.9}
.lupa:hover,.lupa:focus-visible{background:rgba(0,0,0,.88);opacity:1} .ic{width:19px;height:19px}
#lb{position:fixed;inset:0;z-index:50;background:#090909;display:flex;flex-direction:column;color:#eee;outline:none}
#lb[hidden]{display:none}
.lbtop,.lbbot{display:flex;align-items:center;gap:10px;padding:8px 12px;flex:none} .lbtop{justify-content:space-between;font-size:14.5px} #lbrozm{color:#aaa}
.lbmid{flex:1;min-height:0;display:flex;align-items:center;justify-content:center;padding:0 8px}
.lbim{position:relative;display:flex;overflow:hidden}
#lbimg{display:block;max-width:calc(100vw - 16px);max-height:calc(100dvh - 130px);width:auto;height:auto;object-fit:contain} #lbimg[hidden]{display:none}
#lbil{position:relative;box-sizing:border-box;width:min(92vw,880px);min-height:min(60dvh,420px);padding:40px 36px 76px;border:2px solid var(--ill);border-radius:14px;background:#161616;display:flex;align-items:center} #lbil[hidden]{display:none}
#lbilt{margin:0;font-size:clamp(20px,3.4vw,34px);line-height:1.35;font-weight:600}
#lbcrop{position:absolute;border:3px dashed var(--acc);box-shadow:0 0 0 9999px rgba(0,0,0,.45);pointer-events:none} #lbcrop[hidden]{display:none}
.lbbot{justify-content:center}
#lb button{font:inherit;font-size:16px;color:#eee;background:#2a2a28;border:1px solid #444;border-radius:9px;min-height:44px;min-width:44px;padding:0 16px;cursor:pointer}
#lb #lbw{background:var(--acc);color:#111;border-color:var(--acc);font-weight:700} #lb #lbw.jest{background:#2a2a28;color:var(--acc)} #lb #lbx{padding:0 12px}
.siatka{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px;align-items:start;margin-top:12px}
.rc{min-width:0} .rc:has(details[open]){grid-column:1/-1}
.kk{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:8px}
.kf{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:8px;display:block}
.kt{display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin:8px 2px 0} .kt h3{font-size:16.5px;line-height:1.25;margin:0} .kc{font-size:13px;font-weight:700;color:var(--mut);white-space:nowrap}
.kz{font-size:14.5px;line-height:1.4;margin:6px 2px 0}
.szcz{margin:4px 0 0} .szcz>summary{font-size:13.5px;color:var(--mut);padding:6px 2px;border-bottom:0}
.glowa{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;margin:0 0 4px}
@media (max-width:560px){.siatka{grid-template-columns:1fr} .sceny{grid-template-columns:1fr} article.sc.ma-alt{grid-column:auto} .idea{font-size:17px}}
@media (max-width:760px){.pasek{font-size:13px;gap:4px 10px} .pasek button{padding:3px 8px;font-size:13px} #st{font-size:12px} .tekst,.cytat{font-size:16px}}
"""

JS = """
const cards=[...document.querySelectorAll('.pt article')];let tok=0,tm=null;
const li=nr=>document.getElementById('l'+nr);
function stopAll(){tok++;clearTimeout(tm);document.querySelectorAll('audio,video').forEach(a=>{a.onended=null;a.pause();a.currentTime=0});document.querySelectorAll('.gra').forEach(c=>c.classList.remove('gra'))}
function playCard(c,next){
 const t=tok,nr=c.dataset.nr,b=document.querySelector('.play[data-nr="'+nr+'"]'),l=li(nr),d=c.closest('details');if(d)d.open=true;
 c.classList.add('gra');if(l)l.classList.add('gra');c.scrollIntoView({behavior:'smooth',block:'center'});
 let fin=false;const done=()=>{if(fin||t!==tok)return;fin=true;c.classList.remove('gra');if(l)l.classList.remove('gra');if(next)setTimeout(next,350)};
 const a=b.dataset.m?document.getElementById(b.dataset.m):null;
 if(a){a.onended=done;a.onerror=done;a.currentTime=0;a.play().catch(done)}else{tm=setTimeout(done,+b.dataset.ms)}
}
document.querySelectorAll('.play').forEach(b=>b.onclick=()=>{stopAll();playCard(document.getElementById('s'+b.dataset.nr))});
document.getElementById('all').onclick=()=>{stopAll();const t=tok;let i=0;const go=()=>{if(t===tok&&i<cards.length)playCard(cards[i++],go)};go()};
document.querySelectorAll('.spis a').forEach(a=>a.addEventListener('click',()=>{document.querySelector(a.getAttribute('href')).open=true}));
""" + r"""
// --- wybór zdjęcia i uwagi: zapis do serwera (wybory.json) albo do localStorage ---
const KEY=__KLUCZ_TIMELINE__,st=document.getElementById('st'),cw=document.getElementById('cw'),cu=document.getElementById('cu'),dalej=document.getElementById('dalej');
const edyt=[...document.querySelectorAll('[data-k]')],alty=edyt.filter(c=>c.querySelector('.wyb'));
let W={},serwer=false,ostatni=-1,tmS=null,leci=false,brudne=false;
const status=(t,k)=>{st.textContent=t;st.className=k||''};
const wpis=nr=>W[nr]||(W[nr]={});
function czysc(nr){const w=W[nr];if(w&&!w.zdjecie&&!(w.uwaga||'').trim())delete W[nr]}
function licz(){let x=0,z=0;edyt.forEach(c=>{const w=W[c.dataset.k]||{};if(c.querySelector('.wyb')&&w.zdjecie)x++;if((w.uwaga||'').trim())z++});cw.textContent=x+'/'+alty.length;cu.textContent=z;dalej.disabled=x>=alty.length}
function otworz(c,ot,fokus){const ta=c.querySelector('textarea');ta.hidden=!ot;c.querySelector('.nb').setAttribute('aria-expanded',ot);if(ot&&fokus)ta.focus()}
function pokaz(c,pierwszy){
 const w=W[c.dataset.k]||{},wyb=w.zdjecie||'glowne',u=w.uwaga||'',ta=c.querySelector('textarea');
 c.querySelectorAll('.wyb').forEach(f=>{f.setAttribute('aria-checked',f.dataset.w===wyb);f.classList.toggle('jest',!!w.zdjecie&&f.dataset.w===wyb)});
 if(document.activeElement!==ta&&ta.value!==u)ta.value=u;
 c.querySelector('.nb').classList.toggle('ma',!!u.trim());
 if(pierwszy&&u.trim())otworz(c,true)
}
function zapis(opoznienie){
 brudne=true;
 if(!serwer){try{localStorage.setItem(KEY,JSON.stringify(W))}catch(e){}brudne=false;status('zapis tylko w przeglądarce','warn');return}
 status('zapis…');clearTimeout(tmS);tmS=setTimeout(wyslij,opoznienie)
}
async function wyslij(){
 if(leci||!brudne)return;
 leci=true;brudne=false;const cialo=JSON.stringify(W);
 try{const r=await fetch('/wybory',{method:'POST',headers:{'Content-Type':'application/json'},body:cialo,keepalive:cialo.length<60000});if(!r.ok)throw 0;leci=false;if(brudne)wyslij();else status('zapisano','ok')}
 catch(e){leci=false;brudne=true;status('błąd zapisu, ponawiam','warn');clearTimeout(tmS);tmS=setTimeout(wyslij,3000)}
}
function wybierz(f){const c=f.closest('[data-k]'),w=wpis(c.dataset.k);w.zdjecie=f.dataset.w;ostatni=alty.indexOf(c);pokaz(c);licz();zapis(0)}
// --- powiększenie: oryginał z serwera (/oryginal/<id>), bez serwera miniatura ---
const lb=(()=>{
 const L=document.getElementById('lb'),img=document.getElementById('lbimg'),ilp=document.getElementById('lbil'),ilt=document.getElementById('lbilt'),crop=document.getElementById('lbcrop'),txt=document.getElementById('lbtxt'),roz=document.getElementById('lbrozm'),bp=document.getElementById('lbp'),bn=document.getElementById('lbn'),bw=document.getElementById('lbw');
 let figs=[],i=0,skad=null;
 const url=id=>'/oryginal/'+encodeURIComponent(id);
 function pokaz(){
  const f=figs[i],nr=f.closest('article').dataset.nr,id=f.dataset.id,alt=!!f.dataset.w,cap=f.querySelector('figcaption'),b=cap&&cap.querySelector('b'),o=f.querySelector('.o');
  txt.textContent=[nr,alt&&b?b.textContent:'',o?o.textContent:''].filter(Boolean).join(' · ');
  roz.textContent='';crop.hidden=true;
  bp.hidden=bn.hidden=figs.length<2;bw.hidden=!alt;
  const jest=alt&&(W[nr]||{}).zdjecie===f.dataset.w;
  bw.textContent=jest?'✓ Wybrane':'Wybierz to';bw.classList.toggle('jest',jest);
  const il=id==='ilustracja';img.hidden=il;ilp.hidden=!il;
  if(il){const t=f.querySelector('.it');ilt.textContent=t?t.textContent:'';img.removeAttribute('src');return}
  roz.textContent=' · ładuję…';let fb=false;
  img.onload=()=>{roz.textContent=' · '+(fb?'miniatura':img.naturalWidth+'×'+img.naturalHeight);
   const w=(f.dataset.wycinek||'').split(',').map(Number);
   if(!fb&&w.length===4){crop.style.cssText='left:'+w[0]*100+'%;top:'+w[1]*100+'%;width:'+(w[2]-w[0])*100+'%;height:'+(w[3]-w[1])*100+'%';crop.hidden=false}};
  img.onerror=()=>{if(fb){roz.textContent=' · brak obrazu';return}fb=true;const t=f.querySelector('img.ph');if(t)img.src=t.src;else roz.textContent=' · brak obrazu'};
  img.src=url(id);
  figs.forEach((g,k)=>{if(k!==i&&g.dataset.id!=='ilustracja')new Image().src=url(g.dataset.id)})
 }
 function otworz(f){figs=[...f.closest('article').querySelectorAll('figure[data-id]')];i=Math.max(0,figs.indexOf(f));skad=f;L.hidden=false;document.body.style.overflow='hidden';pokaz();L.focus()}
 function zamknij(){L.hidden=true;document.body.style.overflow='';img.removeAttribute('src');if(skad&&skad.focus)skad.focus({preventScroll:true})}
 const krok=d=>{i=(i+d+figs.length)%figs.length;pokaz()};
 bp.onclick=()=>krok(-1);bn.onclick=()=>krok(1);document.getElementById('lbx').onclick=zamknij;
 bw.onclick=()=>{const f=figs[i];if(!f.dataset.w)return;wybierz(f);zamknij()};
 L.addEventListener('click',e=>{if(e.target===L||e.target.classList.contains('lbmid'))zamknij()});
 document.addEventListener('keydown',e=>{if(L.hidden)return;const k=e.key;if(k==='Escape')zamknij();else if(k==='ArrowLeft'&&figs.length>1)krok(-1);else if(k==='ArrowRight'&&figs.length>1)krok(1);else return;e.preventDefault()});
 return{otworz}
})();
document.addEventListener('click',e=>{
 const lp=e.target.closest('.lupa');if(lp){lb.otworz(lp.closest('figure'));return}
 const m=e.target.closest('.main[data-id]');if(m&&!e.target.closest('a')){lb.otworz(m);return}
 const f=e.target.closest('.wyb');if(f&&!e.target.closest('a')){wybierz(f);return}
 const nb=e.target.closest('.nb');if(nb){const c=nb.closest('[data-k]');otworz(c,c.querySelector('textarea').hidden,true)}
});
document.addEventListener('keydown',e=>{const f=e.target.closest&&e.target.closest('.wyb');if(f&&(e.key==='Enter'||e.key===' ')&&e.target===f){e.preventDefault();wybierz(f)}});
document.addEventListener('input',e=>{
 const ta=e.target;if(ta.tagName!=='TEXTAREA')return;
 const c=ta.closest('[data-k]'),nr=c.dataset.k;
 if(ta.value.trim())wpis(nr).uwaga=ta.value;else if(W[nr])delete W[nr].uwaga;
 czysc(nr);pokaz(c);licz();zapis(800)
});
document.addEventListener('focusout',e=>{if(e.target.tagName==='TEXTAREA'&&serwer&&brudne){clearTimeout(tmS);wyslij()}});
dalej.onclick=()=>{
 const n=alty.length;
 for(let k=1;k<=n;k++){const i=(ostatni+k)%n,c=alty[i];
  if(!(W[c.dataset.nr]||{}).zdjecie){ostatni=i;const d=c.closest('details');if(d)d.open=true;c.scrollIntoView({behavior:'smooth',block:'center'});c.classList.add('gra');setTimeout(()=>c.classList.remove('gra'),1400);return}}
};
async function wczytaj(pierwszy){
 try{
  if(location.protocol==='file:')throw 0;
  const r=await fetch('/wybory',{cache:'no-store'});if(!r.ok)throw 0;
  const d=await r.json();if(!d||typeof d!=='object'||Array.isArray(d))throw 0;
  W=d;serwer=true;status('zapisano','ok')
 }catch(e){
  if(!pierwszy)return;
  serwer=false;try{W=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(_){W={}}
  if(!W||typeof W!=='object'||Array.isArray(W))W={};
  status('zapis tylko w przeglądarce','warn')
 }
 edyt.forEach(c=>pokaz(c,pierwszy));licz()
}
function pilne(){if(serwer&&brudne){const cialo=JSON.stringify(W);brudne=false;fetch('/wybory',{method:'POST',headers:{'Content-Type':'application/json'},body:cialo,keepalive:cialo.length<60000}).catch(()=>{})}}
addEventListener('pagehide',pilne);
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='hidden')pilne();else if(serwer&&!brudne&&!leci)wczytaj(false)});
wczytaj(true);
"""

LB = """<svg width="0" height="0" style="position:absolute" aria-hidden="true"><symbol id="ico-lupa" viewBox="0 0 24 24"><circle cx="10" cy="10" r="6" fill="none" stroke="currentColor" stroke-width="2.4"/><path d="M15 15l6 6" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></symbol></svg>
<div id="lb" hidden tabindex="-1" role="dialog" aria-modal="true" aria-label="Powiększenie">
<div class="lbtop"><span><span id="lbtxt"></span><span id="lbrozm"></span></span><button type="button" id="lbx" aria-label="Zamknij">✕</button></div>
<div class="lbmid"><div class="lbim"><img id="lbimg" alt=""><div id="lbil" hidden><p id="lbilt"></p></div><div id="lbcrop" hidden></div></div></div>
<div class="lbbot"><button type="button" id="lbp" aria-label="Poprzednie">‹</button><button type="button" id="lbw">Wybierz to</button><button type="button" id="lbn" aria-label="Następne">›</button></div>
</div>"""
HW = '' if watpliwe else ' hidden'
js_timeline = JS.replace("__KLUCZ_TIMELINE__", json.dumps(KLUCZ).replace("<", r"\u003c"))
page = f'''<!doctype html><html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{BOHATER}: timeline całego filmu</title><style>{CSS}</style></head><body><main>
<h1>{BOHATER}: timeline całego filmu</h1>
<p class="kat">{html.escape(kat_filmu())}</p>
<p class="zakres">{len(sceny)} scen · {liczba_punktow} punktów · zmierzona długość <b>{mmss(total)}</b> (głos Paulina + czas cytatów)</p>
<div class="pasek"><span><span{HW}>wątpliwości <b id="cw">0/{len(watpliwe)}</b> · </span>uwagi <b id="cu">0</b></span><button type="button" id="dalej"{HW}>Następna wątpliwość ›</button><span id="st" role="status"></span></div>
{('<section class="wat" id="wat"><h2>Wątpliwości <span>' + str(len(watpliwe)) + '</span></h2><div class="sceny">' + karty_wat + '</div></section>') if watpliwe else ""}
<h2>Idea filmu</h2>
<button class="all" id="all">▶ Odtwórz cały film</button>
{('<div class="siatka">' + "".join(czesci) + '</div>') if KARTY else '<ol class="spis">' + "".join(spis) + '</ol>' + "".join(czesci)}
</main>{LB}<script>{js_timeline}</script></body></html>'''
H.mkdir(exist_ok=True)
open(os.path.join(H, "timeline.html"), "w", encoding="utf-8", newline="\n").write(page)
json.dump(ORYG, open(os.path.join(H, "oryginaly.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=0, sort_keys=True)  # dla serwer.py (/oryginal/<id>)

print("timeline.html", os.path.getsize(os.path.join(H, "timeline.html")) // 1024, "KB;", len(sceny), "scen;", liczba_punktow, "punktów;", mmss(total), "min:sek")
for p in dane["plan"]:
    ss = [s for s in sceny if s["rozdzial"] == p[0]]
    if ss:
        print(f"  {nazwa(p[0])}: {mmss(sum(czas_sceny[s['nr']] for s in ss))}, {len(ss)} scen")
klipy_brak = [s["nr"] for s in sceny if s["mat"] == "wideo" and not os.path.exists(os.path.join(H, "klipy", f'{s["nr"]}.mp4'))]
print("wątpliwości:", len(watpliwe), "| ilustracje:", sum(1 for s in sceny if s["mat"] == "ilustracja"), "| gospodarz:", sum(1 for s in sceny if s.get("glos") == "gospodarz"))
print("sceny bez obrazu:", len(set(BEZ_OBRAZU)), "| klipy: są", sum(1 for s in sceny if s["mat"] == "wideo") - len(klipy_brak), "brak", len(klipy_brak))
print("uwagi:", brak or "brak")
