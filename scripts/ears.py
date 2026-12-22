#!/usr/bin/env python3
"""ears.py — let Claude "hear" an ad cut. Run with the skill venv:

  ~/.claude/skills/ad-qa/.venv/bin/python ~/ai-video-agent/qa_brain/prep/ears.py <workdir> [--video cut.mp4] [--segs cut_segs.json]

Writes <workdir>/ears.txt (+ ears.json):
  1. SOUND TIMELINE  — AudioSet tags per 1s (AST model): speech, music, device whir/buzz, SFX, silence.
     Use it to confirm music bed, roller/suction SFX on device shots, pops/whooshes, dead air.
  2. VOICES          — every whisper VO segment gets a speaker ID (ECAPA embeddings, clustered),
     estimated age + gender (audeering wav2vec2). Use it for "is hook 3 the narrator?",
     "does the 70-year-old sound 70?", "same voice through the whole body?".
  3. VOICE SUMMARY   — per speaker: segments, time ranges, median age, gender.

Models download once to ~/.cache/huggingface (~1.5 GB total).
"""
import argparse, json, os, subprocess, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np, torch, torch.nn as nn

SR = 16000
DEV = "cpu"  # mps has op gaps for these models; cpu on M-series is fast enough

DEVICE_TAGS = {"Mechanical fan", "Electric shaver, electric razor", "Hair dryer", "Drill", "Buzz", "Hum",
               "Vacuum cleaner", "Sanding", "Grinding", "Electric toothbrush", "Power tool", "Engine",
               "Idling", "Whir", "Sewing machine", "Blender", "Air conditioning", "Rattle", "Mechanisms",
               "Tools", "Motor vehicle (road)", "Static", "White noise", "Pink noise"}
MUSIC_HINT = ("Music", "music", "Song", "Pop", "Electronic", "Hip hop", "Beat", "Drum", "Synthesizer",
              "Piano", "Guitar", "Ambient", "Lo-fi", "Bass", "Techno", "House", "Dance")
SFX_HINT = ("Whoosh", "Swoosh", "Pop", "Click", "Ding", "Bell", "Chime", "Tick", "Camera", "Cash register",
            "Zipper", "Whip", "Boing", "Thump", "Slam", "Glass", "Beep", "Sound effect", "Laughter", "Applause")


def load_audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def separate(video, W):
    """Demucs htdemucs two-stem split -> (vocals, no_vocals) at 16k mono. VO-only stem = cleaner voiceprints/age;
    no-vocals stem = music + SFX, so device whir / pops are audible to the tagger."""
    out = os.path.join(W, "sep", "htdemucs", "mix")
    if not os.path.exists(os.path.join(out, "no_vocals.wav")):
        mix = os.path.join(W, "mix.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-ac", "2", "-ar", "44100", mix], check=True)
        subprocess.run([sys.executable, "-m", "demucs", "--two-stems=vocals", "-n", "htdemucs",
                        "-o", os.path.join(W, "sep"), mix], check=True, capture_output=True)
    return load_audio(os.path.join(out, "vocals.wav")), load_audio(os.path.join(out, "no_vocals.wav"))


def hiband(x, t, win=1.0):
    """4-9 kHz / 0.1-4 kHz energy ratio on the no-vocals stem: roller/suction/whir lifts it."""
    s = x[int(t * SR):int((t + win) * SR)]
    if len(s) < 2048:
        return 0.0
    f = np.abs(np.fft.rfft(s * np.hanning(len(s)))); fr = np.fft.rfftfreq(len(s), 1 / SR)
    return float(f[(fr > 4000) & (fr < 8000)].sum() / (f[(fr > 100) & (fr < 4000)].sum() + 1e-9))


# ---------- 1. sound events (AST / AudioSet) ----------
def sound_timeline(x, win=2.0, hop=1.0):
    from transformers import ASTFeatureExtractor, ASTForAudioClassification
    name = "MIT/ast-finetuned-audioset-10-10-0.4593"
    fe = ASTFeatureExtractor.from_pretrained(name)
    m = ASTForAudioClassification.from_pretrained(name).to(DEV).eval()
    labels = m.config.id2label
    out = []
    t = 0.0
    while t < len(x) / SR - 0.3:
        seg = x[int(t * SR):int((t + win) * SR)]
        if len(seg) < SR * 0.5:
            break
        rms = float(np.sqrt((seg ** 2).mean()) + 1e-9)
        with torch.no_grad():
            p = torch.sigmoid(m(**fe(seg, sampling_rate=SR, return_tensors="pt").to(DEV)).logits)[0].numpy()
        top = np.argsort(-p)[:6]
        tags = [(labels[i], round(float(p[i]), 2)) for i in top if p[i] > 0.08]
        music = max([float(p[i]) for i, l in labels.items() if any(h in l for h in MUSIC_HINT)] or [0])
        device = max([(float(p[i]), l) for i, l in labels.items() if l in DEVICE_TAGS] or [(0, "")])
        sfx = max([(float(p[i]), l) for i, l in labels.items() if any(h in l for h in SFX_HINT)] or [(0, "")])
        nm = [(l, q) for l, q in tags if not any(h in l for h in MUSIC_HINT) and l not in ("Speech", "Silence")]
        out.append({"t": round(t, 1), "db": round(20 * np.log10(rms), 1), "tags": tags, "nonmusic": nm[:3],
                    "hi": round(hiband(x, t + 0.5), 3),
                    "music": round(music, 2), "device": [round(device[0], 2), device[1]],
                    "sfx": [round(sfx[0], 2), sfx[1]]})
        t += hop
    del m  # free AST before the voice models load
    import gc; gc.collect()
    return out


# ---------- 2. voices (ECAPA speaker id + audeering age/gender) ----------
class _Head(nn.Module):
    def __init__(self, cfg, n):
        super().__init__()
        self.dense = nn.Linear(cfg.hidden_size, cfg.hidden_size)
        self.dropout = nn.Dropout(cfg.final_dropout)
        self.out_proj = nn.Linear(cfg.hidden_size, n)

    def forward(self, f):
        return self.out_proj(self.dropout(torch.tanh(self.dense(self.dropout(f)))))


def age_gender_model():
    from transformers import Wav2Vec2Processor, Wav2Vec2Model, Wav2Vec2PreTrainedModel

    class AgeGender(Wav2Vec2PreTrainedModel):
        def __init__(self, cfg):
            super().__init__(cfg)
            self.wav2vec2 = Wav2Vec2Model(cfg)
            self.age = _Head(cfg, 1)
            self.gender = _Head(cfg, 3)
            self.init_weights()

        def forward(self, iv):
            h = self.wav2vec2(iv)[0].mean(1)
            return self.age(h), torch.softmax(self.gender(h), 1)

    name = "audeering/wav2vec2-large-robust-6-ft-age-gender"
    return Wav2Vec2Processor.from_pretrained(name), AgeGender.from_pretrained(name).to(DEV).eval()


_SPK = None


def _ecapa():
    """load ECAPA once and reuse it (voices + section matrix used to load it twice)"""
    global _SPK
    if _SPK is None:
        from speechbrain.inference.speaker import EncoderClassifier
        _SPK = EncoderClassifier.from_hparams("speechbrain/spkrec-ecapa-voxceleb",
                                              savedir=os.path.expanduser("~/.cache/ecapa"), run_opts={"device": DEV})
    return _SPK


def voices(x, segs, thr=0.55):
    from speechbrain.inference.speaker import EncoderClassifier
    spk = _ecapa()
    proc, ag = age_gender_model()
    rows, embs = [], []
    for s in segs:
        a, b = float(s["start"]), float(s["end"])
        if b - a < 0.6:
            continue
        w = x[int(a * SR):int(b * SR)]
        with torch.no_grad():
            e = spk.encode_batch(torch.tensor(w)[None]).squeeze().numpy()
            age, g = ag(torch.tensor(proc(w, sampling_rate=SR).input_values[0])[None])
        g = g[0].numpy()
        rows.append({"start": round(a, 2), "end": round(b, 2), "text": s.get("text", "").strip(),
                     "age": int(round(float(age[0, 0]) * 100)),
                     "gender": ["female", "male", "child"][int(g.argmax())], "gconf": round(float(g.max()), 2)})
        embs.append(e / np.linalg.norm(e))
    # cluster only reliable segments (>=1.5s; short ones under music are noisy), longest first
    dur = [r["end"] - r["start"] for r in rows]
    order = sorted(range(len(rows)), key=lambda i: -dur[i])
    cents, ids = [], [None] * len(rows)
    for i in order:
        if dur[i] < 1.5:
            continue
        sims = [float(embs[i] @ c / np.linalg.norm(c)) for c in cents]
        if sims and max(sims) >= thr:
            k = int(np.argmax(sims)); cents[k] = cents[k] + embs[i]
        else:
            k = len(cents); cents.append(embs[i].copy())
        ids[i] = k
    for i, r in enumerate(rows):
        sims = [float(embs[i] @ c / np.linalg.norm(c)) for c in cents] or [0]
        k = ids[i] if ids[i] is not None else int(np.argmax(sims))
        r["voice"] = chr(65 + k) + ("" if ids[i] is not None else "?")  # "?" = short seg, low confidence
        r["sim_to_voice"] = round(sims[k], 2)
    return rows


def section_matrix(x, sections):
    """sections: 'hook1=0-4.4,hook2=4.5-8.3,body=19-58,cta=59-66' -> cosine matrix of whole-section voiceprints.
    Same voice ~0.65-0.95, different voice ~0.1-0.4. This is the reliable way to answer 'is X the narrator?'."""
    from speechbrain.inference.speaker import EncoderClassifier
    spk = _ecapa()
    E = {}
    for part in sections.split(","):
        k, rng = part.split("=")
        a, b = map(float, rng.split("-"))
        with torch.no_grad():
            e = spk.encode_batch(torch.tensor(x[int(a * SR):int(b * SR)])[None]).squeeze().numpy()
        E[k.strip()] = e / np.linalg.norm(e)
    ks = list(E)
    L = ["SECTION VOICE MATRIX (same voice ~0.65+, different ~<0.45)", "         " + " ".join(f"{k[:8]:>8s}" for k in ks)]
    for a in ks:
        L.append(f"  {a[:7]:7s} " + " ".join(f"{E[a] @ E[b]:8.2f}" for b in ks))
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workdir")
    ap.add_argument("--video", default="cut.mp4")
    ap.add_argument("--segs", default="cut_segs.json")
    ap.add_argument("--thr", type=float, default=0.55, help="speaker cosine threshold (lower = merge more)")
    ap.add_argument("--sections", default="", help="e.g. 'hook1=0-4.4,hook2=4.5-8.3,body=19-58,cta=59-66'")
    a = ap.parse_args()
    W = a.workdir
    video = os.path.join(W, a.video)
    x = load_audio(video)
    try:
        vox, bed = separate(video, W)
        print("separated vocals / music+sfx with demucs", file=sys.stderr)
    except Exception as e:
        print(f"demucs failed ({e}); using full mix", file=sys.stderr)
        vox, bed = x, x
    segs = json.load(open(os.path.join(W, a.segs)))
    segs = segs if isinstance(segs, list) else segs.get("segments", [])

    print("listening: sound events…", file=sys.stderr)
    tl = sound_timeline(bed)
    print("listening: voices…", file=sys.stderr)
    vs = voices(vox, segs, a.thr)

    L = []
    med = float(np.median([r["hi"] for r in tl]) + 1e-9)
    L.append("SOUND TIMELINE — music+SFX stem (VO removed). hi = whir/roller index vs the ad's median (x1.0); "
             "device shots should read >=1.5x with a device/tool tag")
    for r in tl:
        L.append(f"  {int(r['t']//60)}:{r['t']%60:04.1f}  {r['db']:6.1f}dB  music {r['music']:.2f}  hi x{r['hi']/med:4.1f}  "
                 f"device {r['device'][0]:.2f} {r['device'][1][:20]:20s} sfx {r['sfx'][0]:.2f} {r['sfx'][1][:16]:16s} | "
                 + ", ".join(f"{l} {p}" for l, p in r["nonmusic"]))
    mus = [r for r in tl if r["music"] > 0.2]
    L.append(f"  -> music audible in {len(mus)}/{len(tl)} windows; quiet windows (<-45dB): "
             + str([r['t'] for r in tl if r['db'] < -45]))
    L.append("")
    L.append("VOICES (per VO segment: voice id, est. age, gender)")
    for r in vs:
        L.append(f"  {int(r['start']//60)}:{r['start']%60:05.2f}  voice {r['voice']} (sim {r['sim_to_voice']})  "
                 f"~{r['age']}y {r['gender']} ({r['gconf']})  | {r['text'][:70]}")
    L.append("")
    L.append("VOICE SUMMARY")
    for v in sorted(set(r["voice"] for r in vs)):
        rr = [r for r in vs if r["voice"] == v]
        g = max(set(r["gender"] for r in rr), key=[r["gender"] for r in rr].count)
        L.append(f"  voice {v}: {len(rr)} segs, {sum(r['end']-r['start'] for r in rr):.1f}s, median age ~{int(np.median([r['age'] for r in rr]))}, {g}; "
                 f"at " + ", ".join(f"{int(r['start']//60)}:{r['start']%60:04.1f}" for r in rr[:12]))
    if a.sections:
        L.append("")
        L.append(section_matrix(vox, a.sections))
    txt = "\n".join(L)
    open(os.path.join(W, "ears.txt"), "w").write(txt)
    json.dump({"timeline": tl, "voices": vs}, open(os.path.join(W, "ears.json"), "w"))
    print(txt)


if __name__ == "__main__":
    main()
