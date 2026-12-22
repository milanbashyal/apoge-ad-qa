#!/usr/bin/env python3
"""Grab specific moments into one labelled grid for by-eye verification.
  frames.py VIDEO OUT.png T1 T2 ... [--w 360] [--cols 5] [--crop-y 0.6 --crop-h 0.3]
Times in seconds. --crop-* zooms on the caption band (use it to confirm caption text)."""
import argparse, subprocess, os, tempfile
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument('video'); ap.add_argument('out'); ap.add_argument('times', nargs='+', type=float)
ap.add_argument('--w', type=int, default=360); ap.add_argument('--cols', type=int, default=5)
ap.add_argument('--crop-y', type=float); ap.add_argument('--crop-h', type=float, default=0.3)
a = ap.parse_args()
tmp = tempfile.mkdtemp()
vf = f'scale={a.w}:-2'
if a.crop_y is not None:
    vf = f'crop=iw:ih*{a.crop_h}:0:ih*{a.crop_y},' + vf
ims = []
for i, t in enumerate(a.times):
    p = os.path.join(tmp, f'{i}.png')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', a.video, '-frames:v', '1', '-vf', vf, p])
    ims.append((Image.open(p), t))
W = max(im.width for im, _ in ims); H = max(im.height for im, _ in ims)
rows = (len(ims) + a.cols - 1) // a.cols
o = Image.new('RGB', (a.cols * W, rows * (H + 18)), 'white'); d = ImageDraw.Draw(o)
for i, (im, t) in enumerate(ims):
    r, c = divmod(i, a.cols)
    o.paste(im, (c * W, r * (H + 18) + 18)); d.text((c * W + 4, r * (H + 18) + 3), f"{int(t)//60}:{t%60:05.2f}", fill='black')
o.save(a.out); print(a.out)
