#!/usr/bin/env python3
"""Ad QA prep: turns a cut (+ optional reference + script) into review material.

Usage:
  qa_prep.py WORKDIR --cut cut.mp4 [--ref ref.mp4] [--script script.txt]
             [--lang en] [--model medium] [--cap-y 0.62 --cap-h 0.25] [--skip-whisper]

Writes into WORKDIR:
  report.txt        specs, loudness, pacing (cut vs ref), VO-vs-script diff, caption-vs-VO diff
  cut_segs.json     whisper segments (word timestamps), same for ref_segs.json
  caps.txt          deduped caption OCR timeline (HINT ONLY, verify by eye)
  clips.json        detected clip boundaries
  clips_NN.png      every clip: first / middle / last frame (hallucination + clip-selection pass)
  sheet_NN.png      cut at 2 fps with timestamps (caption + continuity pass)
  ref_NN.png        reference at 1 fps
"""
import argparse, json, os, re, subprocess, difflib, glob, shutil, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')  # Windows console defaults to cp1252

HERE = os.path.dirname(os.path.abspath(__file__))


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', **kw)


def probe(p):
    r = sh(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
            'stream=width,height,r_frame_rate:format=duration', '-of', 'json', p])
    j = json.loads(r.stdout)
    s = j['streams'][0]
    num, den = s['r_frame_rate'].split('/')
    return dict(w=s['width'], h=s['height'], fps=float(num) / float(den), dur=float(j['format']['duration']))


def loudness(p):
    r = sh(['ffmpeg', '-nostats', '-i', p, '-af', 'ebur128=peak=true', '-f', 'null', '-'])
    I = re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)
    P = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r.stderr)
    return (float(I[-1]) if I else None, float(P[-1]) if P else None)


def scenes(p, dur, thr=0.25):
    r = sh(['ffmpeg', '-nostats', '-i', p, '-vf', f"select='gt(scene,{thr})',showinfo", '-an', '-f', 'null', '-'])
    c = [0.0] + [float(x) for x in re.findall(r'pts_time:([\d.]+)', r.stderr)] + [dur]
    return [(a, b) for a, b in zip(c, c[1:]) if b - a > 0.15]


def transcribe(model, wav, lang):
    r = model.transcribe(wav, word_timestamps=True, language=lang)
    return r['segments']


def norm(w):
    return re.sub(r"[^\w']", '', w.lower().replace('$', '').replace(',', ''))


def toks(text):
    """split on whitespace, hyphens and OCR column separators, normalise"""
    return [n for n in (norm(x) for x in re.split(r"[\s\-\u2013|]+", text)) if n]


def words_from_segs(segs):
    out = []
    for s in segs:
        for w in s.get('words', []):
            for n in toks(w['word']):
                out.append((n, w['start']))
    return out


def mmss(t):
    return f"{int(t)//60}:{t%60:05.2f}"


def diff(a, b, at, labels):
    """a,b word lists; at = timestamps aligned to b (or a if b empty)."""
    lines = []
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op == 'equal':
            continue
        t = at[min(b1, len(at) - 1)] if at else 0
        lines.append(f"{mmss(t)} {op:7s} {labels[0]}[{' '.join(a[a1:a2])[:140]}] {labels[1]}[{' '.join(b[b1:b2])[:140]}]")
    return lines


def tile(paths_labels, cols, W, H, out):
    from PIL import Image, ImageDraw
    rows = (len(paths_labels) + cols - 1) // cols
    img = Image.new('RGB', (cols * W, rows * (H + 20)), 'white')
    d = ImageDraw.Draw(img)
    for i, (p, lab) in enumerate(paths_labels):
        r, c = divmod(i, cols)
        try:
            img.paste(Image.open(p).resize((W, H)), (c * W, r * (H + 20) + 20))
        except Exception:
            pass
        d.text((c * W + 4, r * (H + 20) + 4), lab, fill='black')
    img.save(out)


def grab(src, t, out, W, H):
    sh(['ffmpeg', '-v', 'error', '-y', '-ss', f'{max(t,0):.3f}', '-i', src, '-frames:v', '1',
        '-vf', f'scale={W}:{H}', out])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('workdir')
    ap.add_argument('--cut', required=True)
    ap.add_argument('--ref')
    ap.add_argument('--script')
    ap.add_argument('--lang', default='en')
    ap.add_argument('--model', default='small')  # medium peaked 6.3 GB RAM; small transcribes ads fine
    ap.add_argument('--cap-y', type=float, default=0.60, help='caption band top as fraction of height')
    ap.add_argument('--cap-h', type=float, default=0.28, help='caption band height fraction')
    ap.add_argument('--skip-whisper', action='store_true')
    a = ap.parse_args()
    # inputs are relative to the caller, not WORKDIR (we chdir below)
    for k in ('cut', 'ref', 'script'):
        if getattr(a, k):
            setattr(a, k, os.path.abspath(getattr(a, k)))
    os.makedirs(a.workdir, exist_ok=True)
    os.chdir(a.workdir)
    rep = []
    cut = probe(a.cut)
    rep.append(f"CUT {a.cut}: {cut['w']}x{cut['h']} {cut['fps']:.3f}fps {cut['dur']:.1f}s"
               f"  -> Frame.io timecode {'DROP-FRAME HH:MM:SS;FF' if abs(cut['fps']-29.97)<0.01 else 'NON-DROP HH:MM:SS:FF'}")
    I, P = loudness(a.cut)
    rep.append(f"LOUDNESS cut: {I} LUFS integrated, true peak {P} dBFS (target ~-14 LUFS, peak <= -1)")
    ref = None
    if a.ref:
        ref = probe(a.ref)
        rI, rP = loudness(a.ref)
        rep.append(f"REF {a.ref}: {ref['w']}x{ref['h']} {ref['fps']:.2f}fps {ref['dur']:.1f}s | {rI} LUFS, peak {rP}")

    # clips + pacing
    cl = scenes(a.cut, cut['dur'])
    json.dump(cl, open('clips.json', 'w', encoding='utf-8'))
    lens = [b - x for x, b in cl]
    rep.append(f"CLIPS cut: {len(cl)} clips, avg {sum(lens)/len(lens):.2f}s, longest: " +
               ', '.join(f"{mmss(x)}({b-x:.1f}s)" for x, b in sorted(cl, key=lambda s: s[0]-s[1])[:6]))
    if ref:
        rcl = scenes(a.ref, ref['dur'])
        rl = [b - x for x, b in rcl]
        rep.append(f"CLIPS ref: {len(rcl)} clips, avg {sum(rl)/len(rl):.2f}s")

    # transcripts
    segs = {}
    if not a.skip_whisper:
        import whisper
        m = whisper.load_model(a.model)
        for name, src in (('cut', a.cut), ('ref', a.ref)):
            if not src:
                continue
            sh(['ffmpeg', '-v', 'error', '-y', '-i', src, '-ac', '1', '-ar', '16000', f'{name}.wav'])
            segs[name] = transcribe(m, f'{name}.wav', a.lang)
            json.dump(segs[name], open(f'{name}_segs.json', 'w', encoding='utf-8'))
        del m  # free whisper before OCR + sheets
        import gc; gc.collect()
    else:
        for name in ('cut', 'ref'):
            if os.path.exists(f'{name}_segs.json'):
                segs[name] = json.load(open(f'{name}_segs.json', encoding='utf-8'))
    for name, s in segs.items():
        nw = sum(len(x.get('words', [])) for x in s)
        span = (s[-1]['end'] - s[0]['start']) if s else 1
        rep.append(f"VO PACE {name}: {nw} words / {span:.1f}s = {nw/span:.2f} words/sec")
    if 'cut' in segs and 'ref' in segs:
        def wps(s):
            return sum(len(x.get('words', [])) for x in s) / max(1, s[-1]['end'] - s[0]['start'])
        r = wps(segs['ref']) / wps(segs['cut'])
        if r > 1.08:
            rep.append(f"  !! cut VO is {(r-1)*100:.0f}% slower than the reference -> flag pacing")

    if 'cut' in segs:
        rep.append("\nTRANSCRIPT (cut):")
        rep += [f"  {mmss(x['start'])} {x['text'].strip()}" for x in segs['cut']]
    vo = words_from_segs(segs.get('cut', []))
    if a.script and vo:
        sw = toks(open(a.script, encoding='utf-8-sig').read())
        rep.append("\nVO vs SCRIPT (whisper mishears names/numbers; verify by ear before flagging):")
        rep += diff(sw, [w for w, _ in vo], [t for _, t in vo], ('SCRIPT', 'VO')) or ['  none']

    # caption OCR
    shutil.rmtree('ocr', ignore_errors=True)
    os.makedirs('ocr')
    y0 = int(cut['h'] * a.cap_y)
    hh = int(cut['h'] * a.cap_h)
    sh(['ffmpeg', '-v', 'error', '-y', '-i', a.cut, '-vf', f'fps=4,crop={cut["w"]}:{hh}:0:{y0},scale=720:-1', 'ocr/%05d.png'])
    r = sh([sys.executable, os.path.join(HERE, 'ocr.py'), 'ocr'])
    caps, prev = [], None
    for line in r.stdout.splitlines():
        f, _, t = line.partition('\t')
        t = t.strip()
        ts = (int(f[:5]) - 1) / 4
        if t != prev:
            caps.append((ts, t))
            prev = t
    open('caps.txt', 'w', encoding='utf-8').write('\n'.join(f"{mmss(x)}\t{t}" for x, t in caps))
    # dedupe OCR flicker: same caption re-read with/without spaces counts once
    cw, ct, last = [], [], None
    for x, t in caps:
        key = ''.join(toks(t))
        if not key or key == last:
            continue
        last = key
        for n in toks(t):
            cw.append(n)
            ct.append(x)
    if vo and cw:
        rep.append("\nCAPTIONS vs VO (OCR HINT ONLY. Noise sources: packaging/overlay text, glued words like 'ifyou',"
                   " and identical back-to-back captions (e.g. a repeated line) collapsing into a 'delete'."
                   " Confirm every hit on the frame with frames.py --crop-y before flagging):")
        rep += diff([w for w, _ in vo], cw, ct, ('VO', 'CAP'))
    q = [f"{mmss(x)} {t}" for x, t in caps if '?' in t]
    rep.append(f"\nCAPTIONS with '?': {q if q else 'NONE - check every question in the script has one'}")
    punct = sum(1 for _, t in caps if re.search(r'[.,!?]', t))
    rep.append(f"CAPTIONS with any punctuation: {punct}/{len(caps)}")

    # visual sheets
    from PIL import Image  # noqa
    W = 300
    H = int(W * cut['h'] / cut['w'])
    shutil.rmtree('cl', ignore_errors=True)
    os.makedirs('cl')
    items = []
    for i, (x, b) in enumerate(cl):
        for j, t in enumerate((x + 0.1, (x + b) / 2, b - 0.12)):
            p = f'cl/{i:03d}_{j}.png'
            grab(a.cut, t, p, W, H)
            items.append((p, f"clip{i} {mmss(t)}"))
    for old in glob.glob('clips_*.png') + glob.glob('sheet_*.png') + glob.glob('ref_*.png'):
        os.remove(old)
    per = 24  # 8 clips x 3 frames
    for s in range(0, len(items), per):
        tile(items[s:s + per], 6, W, H, f'clips_{s//per:02d}.png')
    for name, src, fps, info in (('sheet', a.cut, 2, cut), ('ref', a.ref, 1, ref)):
        if not src:
            continue
        d = f'_{name}'
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        w2 = 216
        h2 = int(w2 * info['h'] / info['w'])
        sh(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', f'fps={fps},scale={w2}:{h2}', f'{d}/%05d.png'])
        fr = sorted(glob.glob(f'{d}/*.png'))
        lab = [(p, mmss(i / fps)) for i, p in enumerate(fr)]
        for s in range(0, len(lab), 40):
            tile(lab[s:s + 40], 10, w2, h2, f'{name}_{s//40:02d}.png')

    open('report.txt', 'w', encoding='utf-8').write('\n'.join(rep))
    print('\n'.join(rep[:12]))
    print(f"\nwrote report.txt, caps.txt, {len(glob.glob('clips_*.png'))} clips sheets, "
          f"{len(glob.glob('sheet_*.png'))} cut sheets, {len(glob.glob('ref_*.png'))} ref sheets in {os.getcwd()}")


if __name__ == '__main__':
    main()
