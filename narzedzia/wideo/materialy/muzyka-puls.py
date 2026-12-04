"""Pomiar 'dudnienia' utworow: puls niskiego pasma 35-160 Hz (autokorelacja onsetow) i gornego >2 kHz (perkusja). Kolumny: plik | s | puls_nisko | puls_gora | nisko/gora. Uzycie: python muzyka-puls.py <wzorzec.mp3> [...], np. 'muzyka/*.mp3'."""
import subprocess,numpy as np,glob,os,sys,json
SR=8000
def a(p):
    return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,dtype='<f4')
pl=sorted({p for w in sys.argv[1:] for p in glob.glob(w)},key=os.path.basename)
seen=set();out=[]
for p in pl:
    n=os.path.basename(p)
    if n in seen: continue
    seen.add(n);x=a(p)
    if len(x)<SR*20: continue
    hop=256;w=1024
    fr=np.lib.stride_tricks.sliding_window_view(x,w)[::hop]*np.hanning(w)
    S=np.abs(np.fft.rfft(fr,axis=1));f=np.fft.rfftfreq(w,1/SR)
    low=S[:,(f>35)&(f<160)].sum(1);hi=S[:,f>2000].sum(1)
    def puls(e):
        d=np.maximum(np.diff(np.log(e+1e-6)),0);d=d-d.mean()
        ac=np.correlate(d[:6000],d[:6000],'full')[len(d[:6000])-1:];ac/=ac[0]+1e-9
        lag=slice(int(0.25*SR/hop),int(1.5*SR/hop));return float(ac[lag].max())
    out.append((n,round(len(x)/SR),round(puls(low),3),round(puls(hi),3),round(float(np.log10(low.mean()/hi.mean())),2)))
for o in sorted(out,key=lambda o:o[2]): print(*o,sep=' | ')
