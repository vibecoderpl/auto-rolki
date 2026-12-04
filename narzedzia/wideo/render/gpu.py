"""Liczenie klatek 2.5D na GPU (OpenGL przez moderngl, kontekst bez okna). Proces v31 (render na GPU).

Co robi GPU: składanie warstw (tło z mapą głębi, warstwy RGBA), kamera i parallaksa, skalowanie, przezroczystość,
ziarno, winieta, napisy/kredyty/karty/postać jako gotowe sprite'y, zanik (fade) i końcowe obcięcie do 8 bitów.
Wzór = silnik.Scena.klatka + film.klatka (matematyka ta sama, float32, interpolacja dwuliniowa, brzeg = najbliższy piksel).

FILM_GPU=1 (domyślnie) włącza; gdy moderngl/OpenGL niedostępne albo scena nie pasuje, film.py wraca na ścieżkę CPU.
Rek = "rekorder": film.py wywołuje swoje stare funkcje rysujące (nalep, wklej, cien, E.rysuj) na Rek zamiast tablicy,
a Rek zapisuje sprite'y; GPU nakłada je w tej samej kolejności.
"""
import os

import numpy as np

W, H = 1920, 1080
GPU_WL = os.environ.get("FILM_GPU", "1") not in ("0", "", "nie", "off")


class Rek:
    """Zbiera sprite'y (RGBA float32 0-255, prosta alfa) w kolejności rysowania; faza "pre" = przed ziarnem/winietą, "post" = po."""

    def __init__(self):
        self.pre, self.post, self.faza = [], [], "pre"

    def dodaj(self, arr, x, y, alfa=1.0, kesz=False, rozmiar=None):
        sprite = (arr, int(x), int(y), float(alfa), kesz)
        if rozmiar is not None:
            sprite += (rozmiar,)
        getattr(self, self.faza).append(sprite)


VS = """#version 330
void main(){
  vec2 v = vec2(float(gl_VertexID & 1), float((gl_VertexID >> 1) & 1));
  gl_Position = vec4(v * 2.0 - 1.0, 0.0, 1.0);
}"""

FS_SCENA = """#version 330
uniform sampler2D tlo; uniform vec2 tlo_n;
uniform float ka, kb, kmed, hmax;
uniform float S0, Z0, Z1, e;
uniform vec2 aq, DX, DY, sh, KOT;
uniform int nl;
uniform sampler2D L0; uniform vec2 L0n; uniform float lk0;
uniform sampler2D L1; uniform vec2 L1n; uniform float lk1;
out vec4 o;
vec2 src(float k, vec2 q){
  float s = S0 * (1.0 + (Z0 + (Z1 - Z0) * k) * e);
  vec2 t = vec2(aq.x + (DX.x + (DX.y - DX.x) * k) * e + sh.x,
                aq.y + (DY.x + (DY.y - DY.x) * k) * e + sh.y);
  return KOT + (q - t) / s;
}
float Kf(float sy){ return ka + kb * clamp(sy, 0.0, hmax); }
void main(){
  vec2 q = gl_FragCoord.xy - 0.5;
  vec2 p = src(kmed, q);
  for (int i = 0; i < 3; i++) p = src(Kf(p.y), q);
  vec3 c = texture(tlo, (p + 0.5) / tlo_n).rgb * 255.0;
  if (nl > 0){ vec4 t = texture(L0, (src(lk0, q) + 0.5) / L0n); c = t.rgb * 255.0 + c * (1.0 - t.a); }
  if (nl > 1){ vec4 t = texture(L1, (src(lk1, q) + 0.5) / L1n); c = t.rgb * 255.0 + c * (1.0 - t.a); }
  o = vec4(c / 255.0, 1.0);
}"""

FS_FX = """#version 330
uniform sampler2D src; uniform sampler2D noise;
uniform float gain, gmoc; uniform int use_noise, use_vig;
out vec4 o;
void main(){
  ivec2 ip = ivec2(gl_FragCoord.xy);
  vec3 v = texelFetch(src, ip, 0).rgb * 255.0;
  if (use_noise == 1) v = v * gain + gmoc * texelFetch(noise, ip / 2, 0).r;
  if (use_vig == 1){
    vec2 d = (vec2(ip) - vec2(960.0, 540.0)) / vec2(960.0, 540.0);
    v *= 1.0 - 0.35 * clamp((d.x * d.x + d.y * d.y - 0.35) / 1.2, 0.0, 1.0);
  }
  o = vec4(v / 255.0, 1.0);
}"""

# Gaussian sigma=0.6, promień 2 i brzeg reflect (jak w scipy.ndimage).
# Jak w SciPy, sumowanie odbywa się w FP64, a wynik każdej osi trafia do R32F.
FS_ZIARNO = """#version 330
#extension GL_ARB_gpu_shader_fp64 : require
uniform sampler2D src;
uniform ivec2 axis;
out float o;
ivec2 reflect_px(ivec2 p, ivec2 n){
  p = max(p, -p - 1);
  return min(p, 2 * n - p - 1);
}
double at(ivec2 p, ivec2 n){ return double(texelFetch(src, reflect_px(p, n), 0).r); }
void main(){
  ivec2 p = ivec2(gl_FragCoord.xy), n = textureSize(src, 0);
  double v = at(p,n) * 0.6638183293849667lf;
  v += (at(p-2*axis,n) + at(p+2*axis,n)) * 0.0025662686485205363lf;
  v += (at(p-axis,n) + at(p+axis,n)) * 0.16552456665899618lf;
  o = float(v);
}
"""


FS_KONIEC = """#version 330
uniform sampler2D src; uniform float fade, skala;
out vec4 o;
void main(){
  vec3 v = texelFetch(src, ivec2(gl_FragCoord.xy), 0).rgb * skala * fade;
  o = vec4(floor(clamp(v, 0.0, 255.0)) / 255.0, 1.0);
}"""

FS_NAKLADKA_MAPY = """#version 330
#extension GL_ARB_gpu_shader5 : require
uniform sampler2D src, nakladka;
uniform ivec2 origin, rozmiar;
out vec4 o;
void main(){
  ivec2 p = ivec2(gl_FragCoord.xy);
  ivec2 q = (p-origin) * textureSize(nakladka, 0) / rozmiar;
  vec4 s = texelFetch(nakladka, q, 0);
  precise vec3 rgb = s.rgb + texelFetch(src, p, 0).rgb * s.a;
  o = vec4(rgb, 1.0);
}"""

VS_SPR = """#version 330
uniform vec4 rect; uniform vec2 scr;
out vec2 uv;
void main(){
  vec2 v = vec2(float(gl_VertexID & 1), float((gl_VertexID >> 1) & 1));
  uv = v;
  gl_Position = vec4((rect.xy + v * rect.zw) / scr * 2.0 - 1.0, 0.0, 1.0);
}"""

FS_SPR = """#version 330
uniform sampler2D spr; uniform float alfa;
in vec2 uv; out vec4 o;
void main(){ vec4 t = texture(spr, uv); o = vec4(t.rgb, t.a * alfa); }"""

# Pillow EXTENT próbuje w środku piksela, a poza obrazem zwraca czarny.
# Wspólne dla papieru i mozaik. Próbki i wynik są kwantowane jak dla RGB8.
FS_EXTENT = """#version 330
uniform sampler2D src;
uniform vec2 origin, step_px;
uniform float opacity, bias;
out vec4 o;
vec3 cubic(vec3 a, vec3 b, vec3 c, vec3 d, float t){
  return b + t * ((c-a) + t * (2.0*(a-b)+c-d + t*(-a+b-c+d)));
}
vec3 at(ivec2 p, ivec2 n){
  return floor(texelFetch(src, clamp(p, ivec2(0), n-1), 0).rgb * 255.0 + bias);
}
vec3 row(ivec2 p, ivec2 n, float t){
  return cubic(at(p+ivec2(-1,0),n), at(p,n), at(p+ivec2(1,0),n), at(p+ivec2(2,0),n), t);
}
void main(){
  ivec2 n = textureSize(src, 0);
  vec2 q = origin + gl_FragCoord.xy * step_px;
  if(any(lessThan(q,vec2(0))) || any(greaterThanEqual(q,vec2(n)))){
    o = vec4(0.0);
    return;
  }
  vec2 p = q - 0.5, d = fract(p);
  ivec2 i = ivec2(floor(p));
  // Pillow powiela poprzedni wiersz, jeśli kolejny wychodzi poza wejście.
  int y0 = clamp(i.y-1,0,n.y-1);
  int y1 = i.y >= 0 ? i.y : y0;
  int y2 = clamp(i.y+1,0,n.y-1);
  int y3 = clamp(i.y+2,0,n.y-1);
  vec3 v = cubic(row(ivec2(i.x,y0),n,d.x), row(ivec2(i.x,y1),n,d.x),
                 row(ivec2(i.x,y2),n,d.x), row(ivec2(i.x,y3),n,d.x), d.y);
  o = vec4(floor(clamp(v,0.0,255.0))/255.0, opacity);
}"""

FS_KOPIA = """#version 330
uniform sampler2D src;
out vec4 o;
void main(){ o = vec4(texelFetch(src, ivec2(gl_FragCoord.xy), 0).rgb, 1.0); }"""



# Limited-range BT.601 and the FFmpeg RGB24 -> YUV420p bicubic chroma kernel.
# The fixed-point shifts preserve the previous x86 swscale rounding.
FS_YUV420 = """#version 330
uniform sampler2D rgb8;
layout(location=0) out float sample8;
ivec3 rgb(ivec2 p) {
    return ivec3(round(texelFetch(rgb8, p, 0).rgb * 255.0));
}
int mulsum(ivec3 a, ivec3 b) {
    return a.r*b.r + a.g*b.g + a.b*b.b;
}
void main() {
    ivec2 p = ivec2(gl_FragCoord.xy);
    ivec2 size = textureSize(rgb8, 0);
    if (p.y < size.y) {
        int y = 16 + ((mulsum(rgb(p), ivec3(8414,16519,3208)) + 16640) >> 15);
        sample8 = float(y) / 255.0;
        return;
    }
    int index = (p.y - size.y) * size.x + p.x;
    int plane = size.x * size.y / 4;
    ivec3 coeff = index < plane ? ivec3(-4865,-9528,14392) : ivec3(14392,-12061,-2332);
    index %= plane;
    int x = 2 * (index % (size.x/2));
    int row = index / (size.x/2);
    int y = 2 * row;
    int weights[8] = int[8](-58,-172,492,1786,1786,492,-172,-58);
    if (row == 0) {
        weights[0] = 2048; weights[1] = 0; weights[2] = 0; weights[3] = 0;
    } else if (row == 1) {
        weights[0] = -230; weights[1] = 0;
    } else if (y == size.y - 4) {
        weights[6] = -230; weights[7] = 0;
    } else if (y == size.y - 2) {
        weights[4] = 2048; weights[5] = 0; weights[6] = 0; weights[7] = 0;
    }
    bool last = y == size.y - 2;
    int sum = last ? (64 << 12) : 7;
    for (int j = 0; j < 8; ++j) {
        ivec2 q = ivec2(x, clamp(y + j - 3, 0, size.y - 1));
        ivec3 pair = rgb(q) + rgb(q + ivec2(1,0));
        int q7 = 2 * ((mulsum(pair, coeff) + (256 << 15) + 512) >> 10);
        int product = q7 * weights[j];
        sum += last ? product : (product >> 16);
    }
    sample8 = float(clamp(sum >> (last ? 19 : 3), 0, 255)) / 255.0;
}"""


class _Ctx:
    def __init__(self):
        import moderngl
        self.mg = moderngl
        self.c = moderngl.create_standalone_context()
        self.nazwa = self.c.info["GL_RENDERER"]
        c = self.c
        self.p_scena = c.program(vertex_shader=VS, fragment_shader=FS_SCENA)
        self.p_fx = c.program(vertex_shader=VS, fragment_shader=FS_FX)
        self.p_kon = c.program(vertex_shader=VS, fragment_shader=FS_KONIEC)
        self.p_spr = c.program(vertex_shader=VS_SPR, fragment_shader=FS_SPR)
        self.vao = {n: c.vertex_array(p, []) for n, p in
                    (("scena", self.p_scena), ("fx", self.p_fx), ("kon", self.p_kon), ("spr", self.p_spr))}
        self.t1 = c.texture((W, H), 4, dtype="f4")
        self.t2 = c.texture((W, H), 4, dtype="f4")
        self.t3 = c.texture((W, H), 4, dtype="f1")
        for t in (self.t1, self.t2, self.t3):
            t.filter = (moderngl.NEAREST, moderngl.NEAREST)
            t.repeat_x = t.repeat_y = False
        self.f1 = c.framebuffer([self.t1])
        self.f2 = c.framebuffer([self.t2])
        self.f3 = c.framebuffer([self.t3])
        self.noise = c.texture((W // 2, H // 2), 1, dtype="f4")
        self.noise.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.kesz_spr = {}          # id(arr) -> (arr, tekstura)
        self.bufory_ziarna = None
        self.ziarno_fp64 = "GL_ARB_gpu_shader_fp64" in c.extensions
        if not self.ziarno_fp64:
            print("RENDER GPU | ziarno: filtr Gaussa na CPU (brak GL_ARB_gpu_shader_fp64)", flush=True)
        self.tekstura_klipu = None
        self.przebiegi = {}
        self.papier = None
        self.mapa = None
        self.yuv420 = None
        self.format_wyjscia = "rgb24"
        self.most_amf = None
        self.blad_transportu = None

    def przebieg(self, shader, cel, tekstury, **parametry):
        if shader not in self.przebiegi:
            p = self.c.program(vertex_shader=VS, fragment_shader=shader)
            self.przebiegi[shader] = (p, self.c.vertex_array(p, []))
        p, vao = self.przebiegi[shader]
        cel.use()
        for i, (nazwa, tex) in enumerate(tekstury.items()):
            tex.use(i)
            p[nazwa].value = i
        for nazwa, wartosc in parametry.items():
            p[nazwa].value = wartosc
        vao.render(self.mg.TRIANGLE_STRIP, vertices=4)

    def extent(self, src, cel, origin, step_px, opacity=1.0, rgb8=False):
        self.przebieg(FS_EXTENT, cel, {"src": src}, origin=origin, step_px=step_px,
                      opacity=opacity, bias=0.5 if rgb8 else 0.0)

    def bufor_mapy(self):
        if self.mapa is None:
            tex = self.tekstura(None, (W, H), 4, "f4", linear=False)
            self.mapa = tex, self.c.framebuffer([tex])
        return self.mapa

    def plansza(self, papier, linie, zoom):
        if self.papier is None:
            a = np.ascontiguousarray(papier / 255.0)
            self.papier = self.tekstura(a.tobytes(), (W, H), 3, "f4", linear=False)
        self.c.disable(self.mg.BLEND)
        self.przebieg(FS_KOPIA, self.f1, {"src": self.papier})
        self.rysuj_sprite(linie)
        if zoom <= 1.001:
            return self.f1, self.t1
        self.extent(self.t1, self.f2, ((W - W / zoom) / 2, (H - H / zoom) / 2), (1 / zoom,) * 2)
        return self.f2, self.t2

    def klip(self, obraz):
        if obraz.size != (W, H):
            raise ValueError(f"rozmiar klatki cytatu: {obraz.size}, oczekiwano {(W, H)}")
        if self.tekstura_klipu is None:
            self.tekstura_klipu = self.tekstura(None, (W, H), 3, linear=False)
        self.tekstura_klipu.write(obraz.tobytes(), alignment=1)
        self.przebieg(FS_KOPIA, self.f1, {"src": self.tekstura_klipu})
        return self.f1, self.t1

    def filtruj_ziarno(self, szum):
        if not self.ziarno_fp64:
            from scipy.ndimage import gaussian_filter

            self.noise.write(gaussian_filter(szum, 0.6))
            return
        if self.bufory_ziarna is None:
            rozmiar = (W // 2, H // 2)
            wej = self.tekstura(None, rozmiar, 1, "f4", linear=False)
            posr = self.tekstura(None, rozmiar, 1, "f4", linear=False)
            self.bufory_ziarna = wej, posr, self.c.framebuffer([posr]), self.c.framebuffer([self.noise])
        wej, posr, f_posr, f_wyj = self.bufory_ziarna
        wej.write(szum)
        self.przebieg(FS_ZIARNO, f_posr, {"src": wej}, axis=(0, 1))
        self.przebieg(FS_ZIARNO, f_wyj, {"src": posr}, axis=(1, 0))

    def tekstura(self, dane, size, komp, dtype="f1", linear=True):
        t = self.c.texture(size, komp, dane, dtype=dtype, alignment=1)
        t.filter = (self.mg.LINEAR, self.mg.LINEAR) if linear else (self.mg.NEAREST, self.mg.NEAREST)
        t.repeat_x = t.repeat_y = False
        return t

    def sprite(self, arr, kesz):
        if kesz and id(arr) in self.kesz_spr:
            return self.kesz_spr[id(arr)][1], False
        a = np.ascontiguousarray((arr / 255.0).astype("f4"))
        t = self.tekstura(a.tobytes(), (a.shape[1], a.shape[0]), 4, "f4", linear=False)
        if kesz:
            if len(self.kesz_spr) >= 24:
                k0 = next(iter(self.kesz_spr))
                self.kesz_spr.pop(k0)[1].release()
            self.kesz_spr[id(arr)] = (arr, t)
            return t, False
        return t, True

    def rysuj_sprite(self, lista):
        c = self.c
        c.enable_only(self.mg.BLEND)
        c.blend_func = self.mg.SRC_ALPHA, self.mg.ONE_MINUS_SRC_ALPHA
        for arr, x, y, alfa, kesz, *rozmiar in lista:
            h, w = arr.shape[:2]
            if rozmiar:
                w, h = rozmiar[0]
            if x >= W or y >= H or x + w <= 0 or y + h <= 0:
                continue
            t, tmp = self.sprite(arr, kesz)
            t.use(0)
            self.p_spr["spr"].value = 0
            self.p_spr["rect"].value = (x, y, w, h)
            self.p_spr["scr"].value = (W, H)
            self.p_spr["alfa"].value = alfa
            self.vao["spr"].render(self.mg.TRIANGLE_STRIP, vertices=4)
            if tmp:
                t.release()
        c.disable(self.mg.BLEND)

    def rgb(self, src, fade, skala=255.0):
        src.use(0)
        self.p_kon["src"].value = 0
        self.p_kon["fade"].value = float(fade)
        self.p_kon["skala"].value = skala
        self.f3.use()
        self.vao["kon"].render(self.mg.TRIANGLE_STRIP, vertices=4)
        if self.format_wyjscia != "rgb24":
            try:
                if self.format_wyjscia == "dx11":
                    with self.most_amf.locked():
                        self.przebieg(FS_YUV420, self.most_amf.fbo, {"rgb8": self.t3})
                    return None
                return self.odczyt_yuv420()
            except Exception as e:
                # Retain the composed GL frame and let the worker retry the
                # segment with a uniform input format.
                self.blad_transportu = repr(e)
        return np.frombuffer(self.f3.read(components=3, alignment=1), np.uint8).reshape(H, W, 3)

    def odczyt_yuv420(self):
        if self.yuv420 is None:
            self.yuv420 = self.c.framebuffer([self.c.texture((W, H * 3 // 2), 1)])
        self.przebieg(FS_YUV420, self.yuv420, {"rgb8": self.t3})
        return np.frombuffer(self.yuv420.read(components=1, alignment=1), np.uint8)

    def plaska(self, baza, rek, fade):
        fbo, tex = baza
        fbo.use()
        self.rysuj_sprite(rek.pre)
        return self.rgb(tex, fade)

    def plaska_mapa(self, baza, rek, fade):
        if "GL_ARB_gpu_shader5" not in self.c.extensions:
            return self.plaska(baza, rek, fade)
        fbo, tex = baza
        # Match CPU blending in float32 RGB 0–255, with separate multiply/add.
        # Only the sprite rectangle is copied back from the scratch framebuffer.
        try:
            for arr, x, y, alfa, _, *rozmiar in rek.pre:
                h, w = arr.shape[:2]
                if rozmiar:
                    w, h = rozmiar[0]
                xa, ya = max(x, 0), max(y, 0)
                xb, yb = min(x + w, W), min(y + h, H)
                if xa >= xb or ya >= yb:
                    continue
                a = arr[..., 3:4] / 255 * alfa
                premult = np.empty_like(arr)
                premult[..., :3] = arr[..., :3] * a
                premult[..., 3:4] = 1 - a
                sprite = self.tekstura(premult.tobytes(), (arr.shape[1], arr.shape[0]), 4, "f4", linear=False)
                try:
                    fbo.scissor = self.f2.scissor = (xa, ya, xb - xa, yb - ya)
                    self.przebieg(FS_NAKLADKA_MAPY, self.f2, {"src": tex, "nakladka": sprite},
                                  origin=(x, y), rozmiar=(w, h))
                    self.przebieg(FS_KOPIA, fbo, {"src": self.t2})
                finally:
                    sprite.release()
        finally:
            fbo.scissor = self.f2.scissor = None
        return self.rgb(tex, fade, skala=1.0)


_CTX = None
_BLAD = None


def kontekst():
    global _CTX, _BLAD
    if _CTX is None and _BLAD is None:
        try:
            _CTX = _Ctx()
        except Exception as e:  # noqa: BLE001
            _BLAD = repr(e)
    return _CTX


def dostepne():
    return GPU_WL and kontekst() is not None


def nazwa():
    k = kontekst()
    return k.nazwa if k else f"brak GPU ({_BLAD})"


class GScena:
    """Scena 2.5D na GPU. kam: słownik kamery jak w film.kamera; tlo: uint8 (h,w,3); K = ka + kb*y (kb=0: stała głębia);
    warstwy: [(uint8 RGBA, k)] (nieprzemnożone; mnoży się tu); do 2 warstw."""

    def __init__(self, kam, tlo, ka, kb, warstwy, kmed):
        import silnik
        assert len(warstwy) <= 2
        self.kam = kam
        self._drg = silnik.drgania
        k = kontekst()
        self.k = k
        self.tlo_n = (tlo.shape[1], tlo.shape[0])
        self.h = tlo.shape[0]
        self.ka, self.kb, self.kmed = float(ka), float(kb), float(kmed)
        self.tex_tlo = k.tekstura(np.ascontiguousarray(tlo).tobytes(), self.tlo_n, 3)
        self.warstwy = []
        for rgba, kk in warstwy:
            a = rgba[..., 3:4].astype(np.uint16)
            p = rgba.copy()
            p[..., :3] = ((rgba[..., :3].astype(np.uint16) * a + 127) // 255).astype(np.uint8)
            self.warstwy.append((k.tekstura(p.tobytes(), (p.shape[1], p.shape[0]), 4), (p.shape[1], p.shape[0]), float(kk)))

    def kamera(self, k, t):
        kam = self.kam
        e = min(max(t / kam["D"], 0.0), 1.0)
        P0, S0, KOT = np.array(kam["P0"], np.float32), kam["S0"], np.array(kam["KOTWICA"], np.float32)
        s = S0 * (1 + (kam["Z0"] + (kam["Z1"] - kam["Z0"]) * k) * e)
        aq = (KOT - P0) * S0
        sh = self._drg(t, kam)
        tx = aq[0] + (kam["DX0"] + (kam["DX1"] - kam["DX0"]) * k) * e + sh[0]
        ty = aq[1] + (kam["DY0"] + (kam["DY1"] - kam["DY0"]) * k) * e + sh[1]
        return s, tx, ty

    def zwolnij(self):
        self.tex_tlo.release()
        for t, _, _ in self.warstwy:
            t.release()

    def klatka(self, t, rek, ziarno=None, winieta=True, fade=1.0):
        """-> uint8 (H,W,3). ziarno = (gain, biały szum (H/2,W/2) float32, moc) albo None."""
        k = self.k
        c = k.c
        kam = self.kam
        p = k.p_scena
        e = min(max(t / kam["D"], 0.0), 1.0)
        P0, S0, KOT = np.array(kam["P0"], np.float32), kam["S0"], np.array(kam["KOTWICA"], np.float32)
        aq = (KOT - P0) * S0
        sh = self._drg(t, kam)
        for n, v in (("ka", self.ka), ("kb", self.kb), ("kmed", self.kmed), ("hmax", float(self.h - 1)),
                     ("S0", float(S0)), ("Z0", float(kam["Z0"])), ("Z1", float(kam["Z1"])), ("e", float(e)),
                     ("aq", (float(aq[0]), float(aq[1]))), ("DX", (float(kam["DX0"]), float(kam["DX1"]))),
                     ("DY", (float(kam["DY0"]), float(kam["DY1"]))), ("sh", (float(sh[0]), float(sh[1]))),
                     ("KOT", (float(KOT[0]), float(KOT[1]))), ("nl", len(self.warstwy)),
                     ("tlo_n", self.tlo_n)):
            p[n].value = v
        p["tlo"].value = 0
        self.tex_tlo.use(0)
        for i, (tex, n, kk) in enumerate(self.warstwy):
            tex.use(1 + i)
            p[f"L{i}"].value = 1 + i
            p[f"L{i}n"].value = n
            p[f"lk{i}"].value = kk
        for i in range(len(self.warstwy), 2):   # nieużywane próbniki muszą wskazywać na jakąś teksturę
            self.tex_tlo.use(1 + i)
            p[f"L{i}"].value = 1 + i
            p[f"L{i}n"].value = (1.0, 1.0)
            p[f"lk{i}"].value = 0.0
        k.f1.use()
        c.viewport = (0, 0, W, H)
        c.disable(k.mg.BLEND)
        k.vao["scena"].render(k.mg.TRIANGLE_STRIP, vertices=4)
        k.f1.use()
        k.rysuj_sprite(rek.pre)
        # ziarno + winieta
        px = k.p_fx
        if ziarno:
            gain, z, moc = ziarno
            k.filtruj_ziarno(z)
            px["gain"].value, px["gmoc"].value, px["use_noise"].value = float(gain), float(moc), 1
        else:
            px["gain"].value, px["gmoc"].value, px["use_noise"].value = 1.0, 0.0, 0
        k.t1.use(0)
        px["src"].value = 0
        k.noise.use(1)
        px["noise"].value = 1
        px["use_vig"].value = 1 if winieta else 0
        k.f2.use()
        k.vao["fx"].render(k.mg.TRIANGLE_STRIP, vertices=4)
        k.rysuj_sprite(rek.post)
        # fade + obcięcie do 8 bitów
        return k.rgb(k.t2, fade)
