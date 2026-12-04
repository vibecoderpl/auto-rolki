"""Wstępny montaż scen do komentowania (RoboNews). Czyta plan-scen.json, tnie klipy (ffmpeg, h264_amf, 1080p30, AAC),
zapisuje 04-sceny/wstepny/<id>.mp4 i 04-sceny/sceny-komentarz.json (format nagrywarki, tryb komentarza).
Plan: {"tytul","slownik",[...],"sceny":[{"id","tytul","notatka","news","rola","zrodlo","kawalki":[{"plik","od","do","tempo"?}]}]}
Dźwięk: oryginał ściszony (0.2), w scenie z rolą "cytat" pełny. Użycie: python wstepny-montaz.py <folder odcinka>"""
import json, os, subprocess, sys
F = sys.argv[1]; P = json.load(open(os.path.join(F, "04-sceny", "plan-scen.json"), encoding="utf-8"))
W = os.path.join(F, "04-sceny", "wstepny"); os.makedirs(W, exist_ok=True)
def dl(p):
    return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p],capture_output=True,text=True).stdout)
lista = []
for s in P["sceny"]:
    vol = 1.0 if s.get("rola") == "cytat" else 0.2
    wej, filt = [], []
    for i, k in enumerate(s["kawalki"]):
        t = k.get("tempo", 1.0)
        wej += ["-ss", str(k["od"]), "-t", str(k["do"] - k["od"]), "-i", os.path.join(F, "zrodla", k["plik"])]
        filt.append(f"[{i}:v]scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,setpts=PTS/{t}[v{i}];"
                    f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,atempo={t},volume={vol}[a{i}]")
    n = len(s["kawalki"])
    fc = ";".join(filt) + ";" + "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
    out = os.path.join(W, f"{s['id']}.mp4")
    r = subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y",*wej,"-filter_complex",fc,"-map","[v]","-map","[a]",
                        "-c:v","h264_amf","-b:v","8M","-c:a","aac","-b:a","160k","-movflags","+faststart",out],capture_output=True,text=True)
    if r.returncode: print("BLAD", s["id"], r.stderr[-400:]); sys.exit(1)
    e = {k: s[k] for k in ("id","tytul","notatka","news","rola","zrodlo") if k in s}
    e["wideo"] = f"wstepny/{s['id']}.mp4"; e["dlugosc"] = round(dl(out), 1); lista.append(e)
    print(s["id"], e["dlugosc"], "s", s["tytul"])
json.dump({"tytul": P["tytul"], "slownik": P["slownik"], "nagrania": "../06-produkcja/nagranie/nagrania", "sceny": lista},
          open(os.path.join(F, "04-sceny", "sceny-komentarz.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("RAZEM", round(sum(e["dlugosc"] for e in lista)), "s")
