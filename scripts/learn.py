#!/usr/bin/env python3
"""Portable RSI loop for ad QA. Any agent can run this after a review.

Local ledgers live under reviews/ (gitignored). Only generic lessons belong in git.

  learn.py pending
  learn.py register --review ID --comment-id CID --timestamp 0:12 --text "..."
  learn.py followup --review ID --comment-id CID --timestamp 0:18 --text "..."
  learn.py exclude --review ID --reason deadline_bulk_delete
  learn.py harvest --review ID --current current.json
  learn.py stats
  learn.py lessons --review ID
  learn.py check-comment --text "..."
  learn.py privacy-check
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
REVIEWS = HERE / "reviews"
PLAYBOOK = HERE / "playbook"
DASHES = re.compile(r"[-–—]")
OR_FIX = re.compile(r"\b(or|alternatively|ideally)\b", re.I)
PRIVATE = re.compile(
    r"(https?://|frame\.io/|f\.io/|notion\.(so|site)/|app\.notion\.com)",
    re.I,
)
MEDIA_FILE = re.compile(r"\b([\w.-]+\.(?:mp4|mov|wav))\b", re.I)
GENERIC_MEDIA = {"cut.mp4", "ref.mp4", "cut.mov", "ref.mov", "cut.wav", "ref.wav"}
EXCLUDE_REASONS = {"deadline_bulk_delete"}


def now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def ledger_path(review_id: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", review_id).strip("._") or "review"
    return REVIEWS / safe / "ledger.json"


def load_ledger(review_id: str) -> dict:
    path = ledger_path(review_id)
    if not path.exists():
        sys.exit(f"no ledger for {review_id}. Register comments first.")
    return json.loads(path.read_text(encoding="utf-8"))


def save_ledger(ledger: dict) -> None:
    path = ledger_path(ledger["review_id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")


def empty_ledger(review_id: str) -> dict:
    return {
        "review_id": review_id,
        "status": "open",
        "exclude_reason": None,
        "created_at": now(),
        "updated_at": now(),
        "comments": [],
        "harvest": None,
    }


def comment_issues(text: str) -> list[str]:
    issues = []
    if DASHES.search(text):
        issues.append("comment contains a dash")
    fix = text.split("\n\n", 1)[-1]
    if OR_FIX.search(fix):
        issues.append("comment offers an alternative fix")
    if PRIVATE.search(text) or any(name.lower() not in GENERIC_MEDIA for name in MEDIA_FILE.findall(text)):
        issues.append("comment contains a private URL or media filename")
    if not text.strip():
        issues.append("comment is empty")
    return issues


def upsert_comment(ledger: dict, comment_id: str, timestamp: str, text: str, source: str) -> None:
    issues = comment_issues(text)
    if issues:
        sys.exit("refusing to register comment: " + "; ".join(issues))
    for item in ledger["comments"]:
        if item["id"] == comment_id:
            item.update(timestamp=timestamp, text=text, source=source, updated_at=now())
            ledger["updated_at"] = now()
            return
    ledger["comments"].append(
        {
            "id": comment_id,
            "timestamp": timestamp,
            "text": text,
            "source": source,
            "registered_at": now(),
            "outcome": "pending",
        }
    )
    ledger["updated_at"] = now()


def load_current(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("comments", [])
    if not isinstance(data, list):
        sys.exit("current.json must be a list of comments or {comments: [...]}")
    return data


def classify_harvest(ledger: dict, current: list[dict]) -> dict:
    current_by_id = {str(c.get("id")): c for c in current if c.get("id") is not None}
    registered_ids = {c["id"] for c in ledger["comments"]}
    kept, deleted, edited = [], [], []
    for item in ledger["comments"]:
        live = current_by_id.get(item["id"])
        if live is None:
            item["outcome"] = "deleted"
            deleted.append(item["id"])
        elif (live.get("text") or "").strip() != item["text"].strip():
            item["outcome"] = "edited"
            edited.append(item["id"])
        else:
            item["outcome"] = "kept"
            kept.append(item["id"])
    human_added = []
    unregistered_agent = []
    for live in current:
        cid = str(live.get("id"))
        if cid in registered_ids:
            continue
        source = (live.get("source") or live.get("author") or "").lower()
        if source in {"agent", "agent_followup", "bot"}:
            unregistered_agent.append(cid)
        else:
            human_added.append(cid)
    agent_total = len(ledger["comments"])
    possible_bulk = agent_total > 0 and len(deleted) == agent_total and not kept and not edited
    return {
        "kept": kept,
        "deleted": deleted,
        "edited": edited,
        "human_added": human_added,
        "unregistered_agent": unregistered_agent,
        "possible_deadline_bulk_delete": possible_bulk,
        "precision": None
        if agent_total == 0
        else round((len(kept) + len(edited)) / agent_total, 3),
    }


def iter_ledgers():
    if not REVIEWS.exists():
        return
    for path in sorted(REVIEWS.glob("*/ledger.json")):
        yield json.loads(path.read_text(encoding="utf-8"))


def cmd_pending(_args):
    rows = [led for led in iter_ledgers() if led.get("status") == "open"]
    if not rows:
        print("no pending reviews")
        return
    for led in rows:
        print(f"{led['review_id']}\t{len(led['comments'])} registered\t{led['updated_at']}")


def cmd_register(args, source="agent"):
    path = ledger_path(args.review)
    ledger = json.loads(path.read_text(encoding="utf-8")) if path.exists() else empty_ledger(args.review)
    if ledger.get("status") == "excluded":
        sys.exit("review is excluded from learning")
    upsert_comment(ledger, args.comment_id, args.timestamp, args.text, source)
    ledger["status"] = "open"
    save_ledger(ledger)
    print(f"registered {args.comment_id} on {args.review} as {source}")


def cmd_exclude(args):
    if args.reason not in EXCLUDE_REASONS:
        sys.exit("reason must be deadline_bulk_delete")
    path = ledger_path(args.review)
    ledger = json.loads(path.read_text(encoding="utf-8")) if path.exists() else empty_ledger(args.review)
    ledger["status"] = "excluded"
    ledger["exclude_reason"] = args.reason
    ledger["updated_at"] = now()
    save_ledger(ledger)
    print(f"excluded {args.review} from learning ({args.reason})")


def cmd_harvest(args):
    ledger = load_ledger(args.review)
    if ledger.get("status") == "excluded":
        print(f"{args.review} is excluded ({ledger.get('exclude_reason')}); harvest skipped")
        return
    result = classify_harvest(ledger, load_current(Path(args.current)))
    if result["unregistered_agent"]:
        sys.exit(
            "unregistered agent comments found: "
            + ", ".join(result["unregistered_agent"])
            + ". Run followup for each one, then harvest again."
        )
    if result["possible_deadline_bulk_delete"] and not args.confirm_rejections:
        print(
            "all registered comments are gone. If Milan bulk deleted them to approve under "
            "deadline pressure, run: learn.py exclude --review "
            f"{args.review} --reason deadline_bulk_delete"
        )
        print("harvest not saved, so this cut cannot poison precision or lessons")
        return
    ledger["harvest"] = result
    ledger["status"] = "harvested"
    ledger["updated_at"] = now()
    save_ledger(ledger)
    print(json.dumps(result, indent=2))


def cmd_stats(_args):
    kept = deleted = edited = added = reviews = excluded = 0
    for led in iter_ledgers():
        if led.get("status") == "excluded":
            excluded += 1
            continue
        harvest = led.get("harvest")
        if not harvest:
            continue
        reviews += 1
        kept += len(harvest["kept"])
        deleted += len(harvest["deleted"])
        edited += len(harvest["edited"])
        added += len(harvest["human_added"])
    posted = kept + deleted + edited
    precision = None if posted == 0 else round((kept + edited) / posted, 3)
    print(
        json.dumps(
            {
                "reviews": reviews,
                "excluded": excluded,
                "kept": kept,
                "edited": edited,
                "deleted": deleted,
                "human_added": added,
                "precision": precision,
            },
            indent=2,
        )
    )


def cmd_lessons(args):
    ledger = load_ledger(args.review)
    if ledger.get("status") == "excluded":
        print("excluded review produces no lessons")
        return
    harvest = ledger.get("harvest")
    if not harvest:
        sys.exit("harvest this review first")
    draft = REVIEWS / ledger_path(args.review).parent.name / "draft-lessons.md"
    lines = [
        "# Draft lessons (local only, do not commit)",
        "",
        "Generalize each point into a brand agnostic rule before editing playbook/lessons.md.",
        "Never copy client names, product names, editor names, URLs, or filenames into git.",
        "",
        f"- kept: {len(harvest['kept'])}",
        f"- edited: {len(harvest['edited'])}",
        f"- deleted: {len(harvest['deleted'])}",
        f"- human added misses: {len(harvest['human_added'])}",
        "",
        "Deleted comments are candidates for Stop posting.",
        "Human added comments are candidates for Always check.",
        "Edited comments are candidates for Write it like Milan.",
        "",
    ]
    draft.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {draft}")
    print("Update playbook/lessons.md with generic rules only, then run privacy-check.")


def cmd_check_comment(args):
    issues = comment_issues(args.text)
    if issues:
        print("FAIL")
        for issue in issues:
            print(f"- {issue}")
        sys.exit(1)
    print("OK")


def cmd_privacy_check(_args):
    bad = []
    for path in [HERE / "README.md", HERE / "START_HERE.md", *PLAYBOOK.glob("*.md")]:
        text = path.read_text(encoding="utf-8")
        media = [name for name in MEDIA_FILE.findall(text) if name.lower() not in GENERIC_MEDIA]
        if PRIVATE.search(text) or media:
            bad.append(str(path.relative_to(HERE)))
    if bad:
        print("private data patterns found in:")
        for item in bad:
            print(f"- {item}")
        sys.exit(1)
    print("OK")


def build_parser():
    p = argparse.ArgumentParser(description="Portable ad QA learning loop")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("pending")
    sub.add_parser("stats")
    sub.add_parser("privacy-check")

    reg = sub.add_parser("register")
    fol = sub.add_parser("followup")
    for sp in (reg, fol):
        sp.add_argument("--review", required=True)
        sp.add_argument("--comment-id", required=True)
        sp.add_argument("--timestamp", required=True)
        sp.add_argument("--text", required=True)

    ex = sub.add_parser("exclude")
    ex.add_argument("--review", required=True)
    ex.add_argument("--reason", required=True)

    hv = sub.add_parser("harvest")
    hv.add_argument("--review", required=True)
    hv.add_argument("--current", required=True)
    hv.add_argument("--confirm-rejections", action="store_true")

    ls = sub.add_parser("lessons")
    ls.add_argument("--review", required=True)

    ck = sub.add_parser("check-comment")
    ck.add_argument("--text", required=True)
    return p


def main():
    args = build_parser().parse_args()
    if args.cmd == "pending":
        cmd_pending(args)
    elif args.cmd == "register":
        cmd_register(args, "agent")
    elif args.cmd == "followup":
        cmd_register(args, "agent_followup")
    elif args.cmd == "exclude":
        cmd_exclude(args)
    elif args.cmd == "harvest":
        cmd_harvest(args)
    elif args.cmd == "stats":
        cmd_stats(args)
    elif args.cmd == "lessons":
        cmd_lessons(args)
    elif args.cmd == "check-comment":
        cmd_check_comment(args)
    elif args.cmd == "privacy-check":
        cmd_privacy_check(args)


if __name__ == "__main__":
    main()
