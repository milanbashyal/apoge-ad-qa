# Apoge ad QA

The `/ad-qa` process, packaged so a bot can run it away from the Mac.

**To use it:** give your bot read access to this repo, then send:

> Read START_HERE.md in milanbashyal/apoge-ad-qa and follow it. Review <brand> ad <number>. Here's the cut and the script.

| File | What it is |
|---|---|
| `START_HERE.md` | Bot instructions |
| `playbook/lessons.md` | What Milan keeps, deletes and adds |
| `playbook/review-rules.md` | The full review pass |
| `playbook/checklist.md` | Mariano's recurring notes |
| `scripts/` | Frame, caption, motion and audio tools |

**Phone vs Mac:** the Mac version also runs the QA brain (Gemini + clip audit), brand bibles and the learning loop. This one doesn't, so use the Mac for final passes.

**Updating:** on the Mac, run `python3 sync.py`, check `git diff`, then commit and push. Don't hand-edit `playbook/`, it gets overwritten.

Private repo. No client footage, scripts or brand docs in here.
