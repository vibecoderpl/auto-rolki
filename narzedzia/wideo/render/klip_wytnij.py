"""Dokładne cięcie klipu (obraz + dźwięk) do rozdz-*/klipy/<nr>.mp4 (silnik film.py bierze go przed klipem z timeline'u).
python klip_wytnij.py <klip_zrodlowy.mp4> <wyjscie.mp4> a-b [c-d ...]    (sekundy; kilka odcinków = sklejone, np. bez pauzy w środku)
Dźwięk: krótkie wejście/wyjście (30/60 ms), 25 kl./s."""
import subprocess, sys
src, out, *seg = sys.argv[1:]
pr = [tuple(map(float, s.split("-"))) for s in seg]
f, ins = [], ""
for i, (a, b) in enumerate(pr):
    f.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS,fps=25[v{i}];[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={b - a - 0.03:.3f}:d=0.03[a{i}]")
    ins += f"[v{i}][a{i}]"
tot = sum(b - a for a, b in pr)
f.append(f"{ins}concat=n={len(pr)}:v=1:a=1[v][a0];[a0]afade=t=out:st={tot - 0.06:.3f}:d=0.06[a]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-filter_complex", ";".join(f), "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", out], check=True)
print(out, f"{tot:.2f} s")
# Logo kanału w rogu klipu (zakaz znaków wodnych): po cięciu przytnij, np.
# ffmpeg -i X.mp4 -vf "crop=iw*0.85:ih*0.82:0:0" -c:v libx264 -crf 14 -pix_fmt yuv420p -c:a copy Xc.mp4   (nowa nazwa = nowy cache klatek)
