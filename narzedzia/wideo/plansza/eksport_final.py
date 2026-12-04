"""Finalne plansze kanału dla silnika filmu: 1920x1080, 25 kl./s, obraz bez dźwięku (h264_amf, wysoki bitrate)
i dźwięk osobno (WAV 48 kHz, 24 bit), dokładnie tej samej długości. Plany czasów obok (plan-*.json).

Start = wersja 4A zaakceptowana 23.11 (zaznaczenie myszką, Delete, plakietka -> play; lekko szybciej: 7,24 s).
Koniec = plakietka na nuty pianina B2 (zaakceptowana 23.11).

Użycie: python eksport_final.py <tlo-start.png> <tlo-koniec.png> <folder_wyjscia> [--z-czerni 0.4]
  Plansza startowa idzie po hooku (proces v49): tło = 1. ujęcie rozdziału 1 po jego rozjaśnieniu;
  --z-czerni S, gdy hook kończy się wyciemnieniem (tło wyłania się z czerni przez S s).
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

import plansza as P
import plansza_wyjscia as M
from plansza import FPS, H, SR, W, Plakietka


def zapisz(klatki, audio, mp4, wav):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_s24le", str(wav)], input=np.clip(audio, -1, 1).astype(np.float64).tobytes(), check=True)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp",
                          "-qp_i", "10", "-qp_p", "12", "-pix_fmt", "yuv420p", str(mp4)], stdin=subprocess.PIPE)
    n = 0
    for k in klatki:
        p.stdin.write(k.tobytes())
        n += 1
    p.stdin.close()
    p.wait()
    return n


def main():
    tlo_s, tlo_k, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    z_czerni = float(sys.argv[sys.argv.index("--z-czerni") + 1]) if "--z-czerni" in sys.argv else 0.0
    (out / "tla").mkdir(parents=True, exist_ok=True)
    for zr, cel in ((tlo_s, out / "tla" / "tlo-start.png"), (tlo_k, out / "tla" / "tlo-koniec.png")):
        if Path(zr).resolve() != cel.resolve():                 # tła już w folderze wyjścia: nie kopiuj na siebie
            shutil.copy2(zr, cel)
    pl = Plakietka()

    # wersja A „lekko szybciej” (właściciel 23.11 po v3 Jobsa): pisanie od 0,28 s, myszka 0,1 s po napisie zza rogu
    plan = M.plan_wariant("zaznacz_play", 0.1, 0.28, 1.0, 1.6, (0.84, 0.97), 0.2)
    if z_czerni:
        plan["z_czerni"] = z_czerni
    tlo = cv2.imread(tlo_s).astype(np.float32) / 255.0
    n = zapisz(M.klatki(plan, tlo, pl), M.audio(plan, plan["dlugosc"]), out / "plansza-start.mp4", out / "plansza-start.wav")
    (out / "plan-start.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    print("start:", n, "klatek =", n / FPS, "s")

    plan = P.plan_koniec()
    tlo = cv2.imread(tlo_k).astype(np.float32) / 255.0
    n = zapisz(P.klatki_koniec(plan, tlo, pl), P.audio_koniec(plan, plan["dlugosc"]), out / "plansza-koniec.mp4",
               out / "plansza-koniec.wav")
    (out / "plan-koniec.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    print("koniec:", n, "klatek =", n / FPS, "s")


if __name__ == "__main__":
    main()
