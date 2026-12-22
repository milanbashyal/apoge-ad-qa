# Apoge ad QA

The `/ad-qa` process, packaged so any agent or tool can run it and improve after every review.

**To use it:** give your bot read access to this repo, then send:

> Read START_HERE.md in milanbashyal/apoge-ad-qa and follow it. Review <brand> ad <number>. Here's the cut and the script.

| File | What it is |
|---|---|
| `START_HERE.md` | Bot instructions, posting rules, and the RSI loop |
| `playbook/lessons.md` | What Milan keeps, deletes and adds |
| `playbook/review-rules.md` | The full review pass |
| `playbook/checklist.md` | Recurring notes |
| `scripts/` | Frame, caption, motion, audio, and learning tools |

**Learning loop:** after Milan prunes a review in Frame.io, run the RSI steps in `START_HERE.md`. Generic lessons go back into `playbook/`. Local ledgers stay in gitignored `reviews/`. Brand bibles and brand specific overrides stay in gitignored `brands/`.

**Updating from the Mac:** `python3 sync.py` refreshes shared scripts and writes Mac playbook previews to `work/sync-preview/`. It does not overwrite `playbook/`, so RSI updates stay put. Merge any new generic Mac rules by hand, then run `python3 scripts/learn.py privacy-check`.

Private repo. No client footage, scripts, brand docs, review URLs, or client names from specific ads in here.
