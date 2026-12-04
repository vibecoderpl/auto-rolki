"""Bridge from the OpenGL YUV420p atlas to native AMF NV12 surfaces (Windows x64).

D3D11 and AMF use the system DLLs. The vtable slots below are the C ABI from
d3d11.h, d3d11_3.h and AMF's public Context, Component, Surface and Buffer headers.
"""
import ctypes as C
from contextlib import ExitStack, contextmanager
from pathlib import Path
import subprocess
import time
import uuid

P, U, I = C.c_void_p, C.c_uint, C.c_int
PP = C.POINTER(P)
REF = C.byref
NV12 = 103
R8, RG8 = 61, 49
AMF_DX11_0, AMF_NV12, AMF_MEMORY_DX11 = 110, 1, 3
AMF_EOF, AMF_REPEAT, AMF_INPUT_FULL, AMF_NEED_MORE_INPUT = 23, 24, 25, 44

COPY_PLANE = b"""
Texture2D<float> atlas : register(t0);
RWTexture2D<unorm float> luma : register(u0);
RWTexture2D<unorm float2> chroma : register(u1);
float pixel(uint offset, uint width, uint height) {
    return atlas.Load(int3(offset % width, height + offset / width, 0));
}
[numthreads(16, 16, 1)]
void y(uint3 p : SV_DispatchThreadID) {
    uint w, h;
    luma.GetDimensions(w, h);
    if (p.x < w && p.y < h) luma[p.xy] = atlas.Load(int3(p.xy, 0));
}
[numthreads(16, 16, 1)]
void uv(uint3 p : SV_DispatchThreadID) {
    uint w, h;
    chroma.GetDimensions(w, h);
    if (p.x < w && p.y < h) {
        uint i = p.y*w+p.x;
        chroma[p.xy] = float2(pixel(i,w*2,h*2), pixel(i+w*h,w*2,h*2));
    }
}
"""


class BladAMF(RuntimeError):
    pass


def _method(obj, slot, result, *args):
    vt = C.cast(obj, C.POINTER(C.POINTER(P))).contents
    return C.WINFUNCTYPE(result, P, *args)(vt[slot])


def _call(obj, slot, result, types=(), *args):
    return _method(obj, slot, result, *types)(obj, *args)


def _check(code, label):
    if code:
        raise BladAMF(f"{label}: 0x{code & 0xffffffff:08x}")


def _out(stack, owner, slot, label, types, *args, amf=False):
    out = P()
    _check(_call(owner, slot, I, (*types, PP), *args, REF(out)), label)
    if not out:
        raise BladAMF(f"{label}: pusty uchwyt")
    stack.callback(_call, out, 1 if amf else 2, U)
    return out


def _guid(value):
    return (C.c_ubyte * 16).from_buffer_copy(uuid.UUID(value).bytes_le)


class _VariantValue(C.Union):
    _fields_ = [('n', C.c_int64), ('pair', I * 2), ('ptr', P), ('rect', I * 4)]


class _Variant(C.Structure):
    _fields_ = [('kind', I), ('value', _VariantValue)]


def _prop(encoder, name, value, kind=2):
    v = _Variant(kind)
    if isinstance(value, tuple):
        v.value.pair[:] = value
    else:
        v.value.n = value
    _check(_call(encoder, 3, I, (C.c_wchar_p, _Variant), name, v), name)


def _bitstream(buffer):
    n = _call(buffer, 24, C.c_size_t)
    ptr = _call(buffer, 25, P)
    return C.string_at(ptr, n)


def _compute_shader(device, d3dcompile, stack, entry):
    code, error = P(), P()
    compiler = d3dcompile.D3DCompile
    compiler.argtypes = [C.c_char_p, C.c_size_t, C.c_char_p, P, P, C.c_char_p,
                         C.c_char_p, U, U, PP, PP]
    hr = compiler(COPY_PLANE, len(COPY_PLANE), None, None, None, entry,
                  b'cs_5_0', 0, 0, REF(code), REF(error))
    with ExitStack() as blobs:
        for blob in (code, error):
            if blob:
                blobs.callback(_call, blob, 2, U)
        if hr:
            msg = C.string_at(_call(error, 3, P)).decode(errors='replace') if error else ''
            raise BladAMF(f"D3DCompile {entry!r}: {msg} ({hr})")
        return _out(stack, device, 18, 'CreateComputeShader', (P, C.c_size_t, P),
                    _call(code, 3, P), _call(code, 4, C.c_size_t), None)


class _Slot:
    def __init__(self, bridge, stack):
        self.texture = bridge.texture(stack, bridge.height, NV12, 0x88)
        self.planes = []
        for plane, fmt in enumerate((R8, RG8)):
            desc = (U * 6)(fmt, 4, 0, plane, 0, 0)  # UAV dimension Texture2D
            self.planes.append(_out(stack, bridge.device3, 58, 'NV12 UAV',
                                    (P, P), self.texture, REF(desc)))
        self.free = True
        # The surface observer can run on an AMF thread. Keep its C callback,
        # vtable and object alive until the encoder has been terminated.
        self.notify = C.WINFUNCTYPE(None, P, P)(self._release)
        self.vt = P(C.cast(self.notify, P).value)
        self.observer = C.pointer(C.pointer(self.vt))

    def _release(self, _observer, _surface):
        self.free = True


class MostAMF:
    def __init__(self, glctx, w, h, fps):
        self.w, self.height, self.fps = w, h, fps
        self.glctx = glctx
        self.stack = ExitStack()
        try:
            self._init()
        except BaseException:
            self.stack.close()
            raise

    def close(self):
        self.stack.close()

    def _init(self):
        st = self.stack
        dx = C.WinDLL('d3d11')
        create = dx.D3D11CreateDevice
        create.argtypes = [P, U, P, U, P, U, U, PP, P, PP]
        self.device, self.immediate = P(), P()
        _check(create(None, 1, None, 0x20, None, 0, 7, REF(self.device),
                      None, REF(self.immediate)), 'D3D11CreateDevice')
        for obj in (self.device, self.immediate):
            st.callback(_call, obj, 2, U)
        iid = _guid('a05c8c37-d2c6-4732-b3a0-9ce0b0dc9ae6')
        self.device3 = _out(st, self.device, 0, 'ID3D11Device3', (P,), REF(iid))
        iid = _guid('9b7e4e00-342c-4106-a19f-4f2704f689f0')
        with ExitStack() as temporary:
            multi = _out(temporary, self.immediate, 0, 'ID3D11Multithread', (P,), REF(iid))
            _call(multi, 5, I, (I,), 1)  # SetMultithreadProtected

        self.gl = C.WinDLL('opengl32', use_last_error=True)
        proc = self.gl.wglGetProcAddress
        proc.argtypes, proc.restype = [C.c_char_p], P

        def entry(name, result, *args):
            ptr = proc(name.encode('ascii'))
            if ptr in (None, 1, 2, 3, P(-1).value):
                raise BladAMF(f"brak {name}")
            return C.WINFUNCTYPE(result, *args, use_last_error=True)(ptr)

        self.atlas = self.texture(st, self.height * 3 // 2, R8, 0x28)
        self.srv = _out(st, self.device, 7, 'R8 SRV', (P, P), self.atlas, None)
        inter = entry('wglDXOpenDeviceNV', P, P)(self.device)
        if not inter:
            raise BladAMF(f"wglDXOpenDeviceNV: {C.get_last_error()}")
        st.callback(entry('wglDXCloseDeviceNV', I, P), inter)
        name = U()
        self.gl.glGenTextures(1, REF(name))
        st.callback(self.gl.glDeleteTextures, 1, REF(name))
        interop = entry('wglDXRegisterObjectNV', P, P, P, U, U, U)
        item = P(interop(inter, self.atlas, name.value, 0x0de1, 1))
        if not item:
            raise BladAMF(f"wglDXRegisterObjectNV R8: {C.get_last_error()}")
        st.callback(entry('wglDXUnregisterObjectNV', I, P, P), inter, item)
        self._lock = entry('wglDXLockObjectsNV', I, P, I, PP)
        self._unlock = entry('wglDXUnlockObjectsNV', I, P, I, PP)
        self.inter, self.item = inter, item
        with self.locked():
            texture = self.glctx.external_texture(name.value, (self.w, self.height * 3 // 2), 1, 0, 'f1')
            self.fbo = self.glctx.framebuffer([texture])
        st.callback(self.fbo.release)
        compiler = C.WinDLL('d3dcompiler_47')
        self.shaders = [_compute_shader(self.device, compiler, st, func) for func in (b'y', b'uv')]

        self.amf = C.CDLL('amfrt64')
        version = C.c_uint64()
        _check(self.amf.AMFQueryVersion(REF(version)), 'AMFQueryVersion')
        self.factory = P()
        self.amf.AMFInit.argtypes = [C.c_uint64, PP]
        _check(self.amf.AMFInit(version, REF(self.factory)), 'AMFInit')
        self.context = _out(st, self.factory, 0, 'CreateContext', (), amf=True)
        _check(_call(self.context, 18, I, (P, I), self.device, AMF_DX11_0), 'AMF InitDX11')
        st.callback(_call, self.context, 13, I)
        self.slots = [_Slot(self, st) for _ in range(8)]
        self.cs_resource = _method(self.immediate, 67, None, U, U, PP)
        self.cs_uav = _method(self.immediate, 68, None, U, U, PP, P)
        self.cs_shader = _method(self.immediate, 69, None, P, P, U)
        self.dispatch = _method(self.immediate, 41, None, U, U, U)
        self.flush = _method(self.immediate, 111, None)

    def texture(self, stack, height, fmt, bind):
        desc = (U * 11)(self.w, height, 1, 1, fmt, 1, 0, 0, bind, 0, 0)
        return _out(stack, self.device, 5, 'CreateTexture2D', (P, P), REF(desc), None)

    @contextmanager
    def locked(self):
        if not self._lock(self.inter, 1, REF(self.item)):
            raise BladAMF(f"wglDXLockObjectsNV: {C.get_last_error()}")
        try:
            yield
        finally:
            if not self._unlock(self.inter, 1, REF(self.item)):
                raise BladAMF(f"wglDXUnlockObjectsNV: {C.get_last_error()}")

    def copy_planes(self, slot):
        ctx = self.immediate
        null = P()
        self.cs_resource(ctx, 0, 1, REF(self.srv))
        for plane in range(2):
            self.cs_shader(ctx, self.shaders[plane], None, 0)
            self.cs_uav(ctx, plane, 1, REF(slot.planes[plane]), None)
            scale = 16 << plane
            self.dispatch(ctx, (self.w + scale - 1) // scale,
                          (self.height + scale - 1) // scale, 1)
            self.cs_uav(ctx, plane, 1, REF(null), None)
        self.cs_resource(ctx, 0, 1, REF(null))
        self.flush(ctx)

    @contextmanager
    def koduj(self, path):
        with ExitStack() as st, Path(path).open('xb') as out:
            enc = _out(st, self.factory, 1, 'CreateComponent AVC', (P, C.c_wchar_p),
                       self.context, 'AMFVideoEncoderVCE_AVC', amf=True)
            for name, value, kind in (
                ('FrameSize', (self.w, self.height), 5), ('FrameRate', (self.fps, 1), 7),
                ('Profile', 77, 2), ('QualityPreset', 2, 2), ('RateControlMethod', 0, 2),
                ('RateControlPreanalysisEnable', 0, 2), ('MinQP', 0, 2), ('MaxQP', 51, 2),
                ('QPI', 18, 2), ('QPP', 20, 2), ('EnableVBAQ', False, 1),
                ('BPicturesPattern', 0, 2), ('QueryTimeout', 1, 2),
            ):
                _prop(enc, name, value, kind)
            _check(_call(enc, 17, I, (I, I, I), AMF_NV12, self.w, self.height), 'AMF Init AVC')
            st.callback(_call, enc, 19, I)
            _prop(enc, 'DeBlockingFilter', True, 1)
            session = _Encoder(self, enc, out)
            yield session
            session.drain()


class _Encoder:
    def __init__(self, bridge, encoder, out):
        self.bridge = bridge
        self.encoder = encoder
        self.out = out
        self.input = self.output = 0
        self.wait_sec = 0.0
        self.max_in_flight = 0

    def receive(self):
        packet = P()
        r = _call(self.encoder, 23, I, (PP,), REF(packet))
        if packet:
            try:
                self.out.write(_bitstream(packet))
                self.output += 1
            finally:
                _call(packet, 1, I)
        if r not in (0, AMF_REPEAT, AMF_EOF, AMF_NEED_MORE_INPUT):
            _check(r, 'AMF QueryOutput')
        return r

    def frame(self):
        b = self.bridge
        start = time.monotonic()
        slot = next((s for s in b.slots if s.free), None)
        while slot is None:
            self.receive()
            slot = next((s for s in b.slots if s.free), None)
            if time.monotonic() - start > 15:
                raise BladAMF('AMF: brak wolnej powierzchni NV12 przez 15 s')
        self.wait_sec += time.monotonic() - start
        b.copy_planes(slot)
        surface = P()
        slot.free = False
        r = _call(b.context, 49, I, (P, PP, P), slot.texture, REF(surface), slot.observer)
        if r or not surface:
            slot.free = True
            raise BladAMF(f'CreateSurfaceFromDX11Native: {r}')
        try:
            if self.input == 0:
                if _call(surface, 13, I) != AMF_MEMORY_DX11:
                    raise BladAMF('AMF: powierzchnia bez pamięci DX11')
                _prop(surface, 'InsertSPS', True, 1)
                _prop(surface, 'InsertPPS', True, 1)
            duration = 10_000_000 // b.fps
            _call(surface, 19, None, (C.c_int64,), self.input * duration)
            _call(surface, 21, None, (C.c_int64,), duration)
            start = time.monotonic()
            while True:
                r = _call(self.encoder, 22, I, (P,), surface)
                if r in (0, AMF_NEED_MORE_INPUT):
                    break
                if r != AMF_INPUT_FULL:
                    _check(r, 'AMF SubmitInput')
                self.receive()
                if time.monotonic() - start > 15:
                    raise BladAMF('AMF SubmitInput: pełna kolejka przez 15 s')
            self.wait_sec += time.monotonic() - start
            self.input += 1
            self.max_in_flight = max(self.max_in_flight, sum(not s.free for s in b.slots))
        finally:
            _call(surface, 1, I)
        self.receive()

    def drain(self):
        start = time.monotonic()
        while True:
            r = _call(self.encoder, 20, I)
            if r in (0, AMF_EOF):
                break
            if r != AMF_INPUT_FULL:
                _check(r, 'AMF Drain')
            self.receive()
            if time.monotonic() - start > 15:
                raise BladAMF('AMF Drain: pełna kolejka przez 15 s')
        while self.receive() != AMF_EOF:
            if time.monotonic() - start > 15:
                raise BladAMF('AMF Drain: brak końca strumienia przez 15 s')
        if self.input != self.output:
            raise BladAMF(f'AMF: {self.output} pakietów z {self.input} klatek')


def remuksuj(raw, mp4, fps):
    subprocess.run(['ffmpeg', '-n', '-loglevel', 'error', '-r', str(fps), '-f', 'h264',
                    '-i', str(raw), '-c:v', 'copy', '-video_track_timescale', str(fps * 512),
                    str(mp4)], check=True)
