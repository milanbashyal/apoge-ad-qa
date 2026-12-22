import json, subprocess, numpy as np, cv2
clips=json.load(open(__import__('sys').argv[1]+'/clips.json'))
cap=cv2.VideoCapture(__import__('sys').argv[1]+'/cut.mp4'); fps=cap.get(5)
def grab(t):
    cap.set(cv2.CAP_PROP_POS_MSEC, t*1000); ok,f=cap.read()
    return f if ok else None
rows=[]
for i,(a,b) in enumerate(clips):
    d=b-a
    ts=np.linspace(a+0.05, b-0.08, max(3,min(8,int(d*3))))
    fr=[grab(t) for t in ts]; fr=[f for f in fr if f is not None]
    g=[cv2.resize(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY),(108,192)).astype(float) for f in fr]
    diffs=[np.mean(np.abs(g[k+1]-g[k])) for k in range(len(g)-1)]
    # global-motion check: compare after best-fit scale (zoom-only) using ECC on first/last
    mot=np.mean(diffs) if diffs else 0
    mid=fr[len(fr)//2]; gm=cv2.cvtColor(mid,cv2.COLOR_BGR2GRAY)
    sharp=cv2.Laplacian(gm,cv2.CV_64F).var(); bright=gm.mean()
    # exposure over every sampled frame (full res luma): blown highlights, crushed shadows, p99
    lum=np.concatenate([cv2.cvtColor(f,cv2.COLOR_BGR2GRAY).ravel() for f in fr]) if fr else gm.ravel()
    hi=float((lum>=245).mean()*100); lo=float((lum<=8).mean()*100); p99=float(np.percentile(lum,99)); p50=float(np.median(lum))
    # zoom-only detection: optical flow divergence pattern
    zoom=''; zoom_s=0.0; zoom_res=0.0
    if len(g)>=2:
        f0=g[0].astype(np.uint8); f1=g[-1].astype(np.uint8)
        flow=cv2.calcOpticalFlowFarneback(f0,f1,None,0.5,3,15,3,5,1.2,0)
        h,w=f0.shape; yy,xx=np.mgrid[0:h,0:w]; rx=xx-w/2; ry=yy-h/2
        r=np.sqrt(rx**2+ry**2)+1e-6
        radial=(flow[...,0]*rx+flow[...,1]*ry)/r
        mag=np.sqrt(flow[...,0]**2+flow[...,1]**2)
        resid=mag.mean()
        # fit pure scale: flow ≈ s*(rx,ry)
        s=(flow[...,0]*rx+flow[...,1]*ry).sum()/(rx**2+ry**2).sum()
        res=np.sqrt((flow[...,0]-s*rx)**2+(flow[...,1]-s*ry)**2).mean()
        zoom=f'{s*100:+.2f}%|res{res:.2f}|mag{resid:.2f}'
        zoom_s, zoom_res = float(s), float(res)
    rows.append((i,a,d,mot,sharp,bright,zoom,hi,lo,p50,p99,zoom_s,zoom_res))
# flags are HINTS for the judge (confirm on the frames). Thresholds calibrated 2026-12-16 on dev:
# dermaq_ad33's six "overexposed" notes all sit on clips with >=3% blown pixels or median luma >=168;
# a correctly exposed cut (sovely_ad30) peaks at 1.1% / 164.
def flags(i,a,d,mot,sharp,bright,zoom,hi,lo,p50,p99,zoom_s=0.0,zoom_res=0.0):
    out=[]
    if hi>=3 or p50>=168: out.append('OVEREXPOSED?')
    if lo>=15 or p50<=45: out.append('UNDEREXPOSED?')
    if mot<9 and d>=2: out.append('LOW-MOTION')
    if d>=3: out.append('LONG')
    # Digital zoom-in is banned on every cut. Tiny residual + positive scale = Ken Burns / punch-in.
    if zoom_s>=0.012 and zoom_res<=0.45: out.append('ZOOM-IN?')
    return ' '.join(out)
print('clip start dur | mot = mean frame-to-frame change (under ~9 = little happens) | sharp = Laplacian variance | '
      'bri = mean luma | zoom = scale%|residual|magnitude (tiny residual with nonzero scale = zoom-only still) | '
      'hi = % pixels blown (luma>=245) | lo = % crushed (<=8) | p50/p99 = luma median/99th pct | flags')
for r in rows: print('%3d %6.2f %5.2fs mot=%5.2f sharp=%6.0f bri=%4.0f %s hi=%4.1f%% lo=%4.1f%% p50=%3.0f p99=%3.0f'%r[:11] + '  ' + flags(*r))
