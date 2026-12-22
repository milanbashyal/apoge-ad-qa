#!/usr/bin/env python3
"""Seconds -> Frame.io timecode.  tc.py FPS SEC [SEC ...]
29.97 -> drop-frame HH:MM:SS;FF   |  anything else -> non-drop HH:MM:SS:FF (start TC 0)."""
import sys


def tc(fps, t):
    if abs(fps - 29.97) < 0.01:
        n = round(t * 30000 / 1001)
        D, M = divmod(n, 17982)
        n += 18 * D + (2 * ((M - 2) // 1798) if M >= 2 else 0)
        return f"00:{n//1800%60:02d}:{n//30%60:02d};{n%30:02d}"
    r = round(fps)
    n = round(t * r)
    return f"{n//(r*3600):02d}:{n//(r*60)%60:02d}:{n//r%60:02d}:{n%r:02d}"


if __name__ == '__main__':
    fps = float(sys.argv[1])
    for s in sys.argv[2:]:
        print(s, tc(fps, float(s)))
