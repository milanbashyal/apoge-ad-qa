import json,sys,subprocess,numpy as np
SR=44100
def load(p):
    r=subprocess.run(["ffmpeg","-v","error","-i",p,"-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True,check=True).stdout
    return np.frombuffer(r,np.float32).copy()
def db(x): return 10*np.log10(x+1e-12)
def stats(v,bed,segs,labels=None):
    out=[]
    for i,s in enumerate(segs):
        a,b=s['start'],s['end']
        if b-a<0.6: continue
        x=v[int(a*SR):int(b*SR)]
        if len(x)<4096: continue
        F=np.abs(np.fft.rfft(x*np.hanning(len(x))))**2; fr=np.fft.rfftfreq(len(x),1/SR)
        c=np.cumsum(F); roll=fr[np.searchsorted(c,0.95*c[-1])]
        hf=db(F[(fr>6000)&(fr<12000)].sum()/F[(fr>300)&(fr<3000)].sum())
        top=db(F[(fr>12000)&(fr<16000)].sum()/F[(fr>300)&(fr<3000)].sum())
        rms=db(np.mean(x**2))
        nxt=segs[i+1]['start'] if i+1<len(segs) else b+2
        tail=None
        if nxt-b>0.4:
            t=v[int((b+0.06)*SR):int((b+0.26)*SR)]; tail=db(np.mean(t**2))-rms
        fr20=np.array([np.mean(x[j:j+882]**2) for j in range(0,len(x)-882,882)])
        dyn=db(np.percentile(fr20,95))-db(np.percentile(fr20,10))
        bl=db(np.mean(bed[int(a*SR):int(b*SR)]**2))-rms
        out.append(dict(t=a,who=(labels[i] if labels else '?'),roll=roll,hf=hf,top=top,rms=rms,tail=tail,dyn=dyn,bed=bl,text=s['text'][:50]))
    return out
