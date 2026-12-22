#!/usr/bin/env python3
"""Caption OCR for every PNG in a folder (cross-platform, replaces the macOS Vision tool).
  ocr.py DIR   ->  prints "<file>\t<line | line | ...>" per image, sorted by name.
Uses RapidOCR (ONNX, CPU). Models ship inside the pip package, no download."""
import os, re, sys, unicodedata
sys.stdout.reconfigure(encoding='utf-8', errors='replace')  # Windows console defaults to cp1252
from rapidocr_onnxruntime import RapidOCR

d = sys.argv[1]
eng = RapidOCR()
CJK = re.compile(r'[\u3000-\u9fff\uac00-\ud7af]')  # default model is zh+en: drop stray CJK reads
for f in sorted(x for x in os.listdir(d) if x.endswith('.png')):
    res, _ = eng(os.path.join(d, f))
    # top-to-bottom, then left-to-right, like Vision's reading order
    lines = sorted(res or [], key=lambda r: (round(r[0][0][1] / 12), r[0][0][0]))
    txt = [CJK.sub('', unicodedata.normalize('NFKC', r[1])).strip()  # NFKC: full-width ？ -> ?
           for r in lines if r[2] > 0.5]
    print(f"{f}\t{' | '.join(t for t in txt if t)}", flush=True)
