#!/usr/bin/env python3
"""Mac only: refresh shared scripts from the live /ad-qa skill.

Playbook markdown in this repo is the portable source of truth. Agents update it
through the RSI loop after each review, so this script no longer overwrites
playbook/*.md. Mac copies are written to work/sync-preview/ for a manual merge.

Nothing under ~/ai-video-agent/brands/<brand>/ is read: client data stays on the Mac.
Local brand overrides belong in gitignored brands/<slug>/ folders.
"""
import re, shutil
from pathlib import Path

HERE, HOME = Path(__file__).resolve().parent, Path.home()
SKILL = HOME / ".claude/skills/ad-qa/SKILL.md"
ENGINE = HOME / "ai-video-agent"
CHECK = HOME / "Desktop/milan brain/areas/Apoge/training/Ad QA Checklist.md"
KEEP = ["## 2b.", "## 2c.", "## 3.", "## 3b.", "## 4."]
PATHS = [("~/.claude/skills/ad-qa/.venv/bin/python", "python3"), ("~/ai-video-agent/qa_brain/prep/", "scripts/"),
         ("$D/motion@v1/motion.txt", "work/motion.txt"), ("$D/prep@v0 --video ../cut.mp4", "work"), ("$D/", "work/"), ("$P/", "scripts/")]
HEAD = "<!-- mac sync preview, merge by hand into playbook/ -->\n"
PREVIEW = HERE / "work" / "sync-preview"

secs = re.split(r"(?m)^(?=## )", SKILL.read_text())
picked = [next((s for s in secs if s.startswith(k)), None) for k in KEEP]
assert all(picked), f"SKILL.md sections moved: {[k for k, s in zip(KEEP, picked) if not s]}"
rules = "".join(picked)
for a, b in PATHS:
    rules = rules.replace(a, b)
PREVIEW.mkdir(parents=True, exist_ok=True)
(PREVIEW / "review-rules.md").write_text(HEAD + "# Review rules\n\n" + rules.rstrip() + "\n")

# lessons: the rules only. The "(e.g. ...)" evidence quotes client ads, so it's dropped.
les = (ENGINE / "brands/lessons.md").read_text()
les = re.sub(r"(?m) \(e\.g\. .*\)$", "", les[les.index("## "):])
assert "(e.g." not in les, "a lesson example wasn't stripped"
(PREVIEW / "lessons.md").write_text(HEAD + "# Milan's lessons (all brands)\n\n" + les.rstrip() + "\n")

chk = re.sub(r"\A---\n.*?\n---\n", "", CHECK.read_text(), flags=re.S)
chk = re.sub(r"(?m)^(Related:|\*\*Editor-facing short version).*\n", "", chk)
(PREVIEW / "checklist.md").write_text(HEAD + chk.lstrip())

for f in ("tc.py", "vq.py", "frames.py", "ears.py"):  # qa_prep.py, ocr.py, motion.py, learn.py are this repo's own
    shutil.copy2(ENGINE / "qa_brain/prep" / f, HERE / "scripts" / f)
print("synced scripts. Playbook markdown was left unchanged.")
print("Mac previews are in work/sync-preview/. Merge any new generic rules by hand, then run:")
print("  python3 scripts/learn.py privacy-check")
