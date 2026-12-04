"""Nowe nagrania z oficjalnych kanałów YouTube firm robotycznych od daty OD (RRRRMMDD).
Użycie: python kanaly-tydzien.py 20261121 wynik.tsv [videos|shorts]"""
import sys, time, yt_dlp
OD, WYN = sys.argv[1], sys.argv[2]
ZAKLADKA = sys.argv[3] if len(sys.argv) > 3 else "videos"  # videos albo shorts
KANALY = ["@unitreerobotics", "@UBTECHRobotics", "@AgiBot-Official", "@AgiBotOfficial", "@Tesla", "@figureai",
          "@1xtech", "@BostonDynamics", "@XPENGMOTORS", "@FourierRobotics", "@EngineAIRobotics", "@GalbotRobotics",
          "@AgilityRobotics", "@Apptronik", "@XiaomiGlobal", "@sundayrobotics", "@physicalintelligence", "@nvidia",
          "@kepler_robot", "@LimXDynamics", "@DEEPRobotics", "@Leju_Robotics"]
flat = dict(quiet=True, extract_flat=True, playlistend=8, skip_download=True, ignoreerrors=True)
pelne = dict(quiet=True, skip_download=True, ignoreerrors=True, extractor_args={"youtube": {"lang": ["en"]}})
out = open(WYN, "w", encoding="utf-8")
out.write("kanal\tdata\twyswietlenia\tdlugosc_s\turl\ttytul\n")
for k in KANALY:
    try:
        with yt_dlp.YoutubeDL(flat) as y:
            info = y.extract_info(f"https://www.youtube.com/{k}/{ZAKLADKA}", download=False)
    except Exception as e:
        print(k, "BLAD", e, flush=True); continue
    if not info:
        print(k, "brak kanalu", flush=True); continue
    n = 0
    for e in (info.get("entries") or []):
        if not e: continue
        with yt_dlp.YoutubeDL(pelne) as y:
            v = y.extract_info(f"https://www.youtube.com/watch?v={e['id']}", download=False)
        time.sleep(1)
        if not v: continue
        d = v.get("upload_date") or ""
        if d < OD: break
        n += 1
        out.write(f"{k}\t{d}\t{v.get('view_count')}\t{v.get('duration')}\t{v.get('webpage_url')}\t{v.get('title')}\n"); out.flush()
    print(k, "nowych:", n, flush=True)
out.close(); print("KONIEC", flush=True)
