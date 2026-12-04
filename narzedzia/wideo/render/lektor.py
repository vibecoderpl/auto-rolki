"""Lektorka filmu (Gemini TTS, Aoede, Vertex AI): jedna scena = jeden plik -> 06-produkcja/<rozdz>/glos/<nr>.wav.

python lektor.py <rozdzial> [nr ...]   (bez nr: wszystkie sceny z tekstem; istniejące pliki pomija, -f nadpisuje)
Logika jak test-styl-1/lektor.py. Krótka wskazówka stylu (dłuższa bywa czytana na głos).
"""
import json, re, sys, wave
from pathlib import Path
from google import genai
from google.genai import types

F = Path(__file__).resolve().parents[2]
PROJECT = "gen-lang-client-0534394568"
LOCATIONS = ["us-central1", "global"]
MODELS = ["gemini-2.5-flash-preview-tts", "gemini-2.5-pro-preview-tts"]
STYLE = "Powiedz ciepło, spokojnie, jak narratorka filmu dokumentalnego: "


STYLE_GOSP = "Powiedz naturalnie, spokojnie, w pierwszej osobie, jak gospodarz kanału: "


WYMOWA = [(r"\bGTA\b", "Gie Te A")]  # przykład: wymowa skrótu w TTS


def tts(tekst, out, glos="Aoede", styl=None):
    for a, b in WYMOWA:
        tekst = re.sub(a, b, tekst)
    styl = STYLE if styl is None else styl
    cfg = types.GenerateContentConfig(response_modalities=["AUDIO"], speech_config=types.SpeechConfig(
        voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=glos))))
    for loc in LOCATIONS:
        c = genai.Client(vertexai=True, project=PROJECT, location=loc)
        for m in MODELS:
            try:
                p = c.models.generate_content(model=m, contents=styl + tekst, config=cfg).candidates[0].content.parts[0]
                rate = int((re.search(r"rate=(\d+)", p.inline_data.mime_type or "") or [0, 24000])[1])
                with wave.open(str(out), "wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(p.inline_data.data)
                print(f"[tts] {out.name} {len(p.inline_data.data) / 2 / rate:.1f} s ({m} @ {loc})", flush=True)
                return
            except Exception as e:  # noqa: BLE001
                print(f"[tts] FAIL {m} @ {loc}: {str(e)[:120]}", flush=True)
    raise SystemExit(f"TTS nie zadziałał: {out.name}")


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "-f"]
    roz, nry = a[0], set(a[1:])
    sc = json.loads((F / "04-scenariusz/sceny.json").read_text(encoding="utf-8"))["sceny"]
    out = F / "06-produkcja" / f"rozdz-{roz}" / "glos"
    out.mkdir(parents=True, exist_ok=True)
    for s in sc:
        if s["rozdzial"] != roz or not s.get("tekst") or (nry and s["nr"] not in nry):
            continue
        p = out / f"{s['nr']}.wav"
        if p.exists() and "-f" not in sys.argv:
            continue
        if s.get("glos") != "lektorka":  # gospodarz = nagranie właściciela, klip = oryginał
            continue
        tts(s["tekst"], p)
