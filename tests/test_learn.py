#!/usr/bin/env python3
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEARN = ROOT / "scripts" / "learn.py"


def run(args, cwd, check=True):
    env = os.environ.copy()
    return subprocess.run(
        [sys.executable, str(LEARN), *args],
        cwd=cwd,
        text=True,
        capture_output=True,
        check=check,
        env=env,
    )


class LearnLoopTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = Path(self.tmp.name)
        (self.cwd / "scripts").mkdir()
        (self.cwd / "playbook").mkdir()
        (self.cwd / "README.md").write_text("ok\n", encoding="utf-8")
        (self.cwd / "START_HERE.md").write_text("ok\n", encoding="utf-8")
        (self.cwd / "playbook" / "lessons.md").write_text("ok\n", encoding="utf-8")
        # learn.py resolves paths from its own file location, so copy the repo script
        # into a fake repo root by running the real script against the real repo.
        # Isolation uses unique review ids under the real gitignored reviews/ folder.
        self.review = f"test-{os.getpid()}-{id(self)}"

    def tearDown(self):
        review_dir = ROOT / "reviews" / self.review
        if review_dir.exists():
            for child in review_dir.iterdir():
                child.unlink()
            review_dir.rmdir()
        self.tmp.cleanup()

    def test_comment_rejects_dashes_and_alternatives(self):
        bad = run(["check-comment", "--text", "swap this clip - or use another shot"], cwd=ROOT, check=False)
        self.assertNotEqual(bad.returncode, 0)
        good = run(
            ["check-comment", "--text", "this clip is used twice at 0:04 and 0:18\n\nlets use a different angle"],
            cwd=ROOT,
        )
        self.assertEqual(good.returncode, 0)

    def test_followup_is_not_a_human_miss(self):
        run(
            [
                "register",
                "--review",
                self.review,
                "--comment-id",
                "c1",
                "--timestamp",
                "0:04",
                "--text",
                "logo is garbled\n\nlets use the real pack",
            ],
            cwd=ROOT,
        )
        run(
            [
                "followup",
                "--review",
                self.review,
                "--comment-id",
                "c2",
                "--timestamp",
                "0:11",
                "--text",
                "hands look stiff\n\nlets use a natural two hand grab",
            ],
            cwd=ROOT,
        )
        current = self.cwd / "current.json"
        current.write_text(
            json.dumps(
                [
                    {"id": "c1", "text": "logo is garbled\n\nlets use the real pack"},
                    {"id": "c2", "text": "hands look stiff\n\nlets use a natural two hand grab"},
                ]
            ),
            encoding="utf-8",
        )
        harvested = run(["harvest", "--review", self.review, "--current", str(current)], cwd=ROOT)
        result = json.loads(harvested.stdout)
        self.assertEqual(result["human_added"], [])
        self.assertEqual(sorted(result["kept"]), ["c1", "c2"])

    def test_unregistered_agent_followup_blocks_harvest(self):
        run(
            [
                "register",
                "--review",
                self.review,
                "--comment-id",
                "c1",
                "--timestamp",
                "0:04",
                "--text",
                "caption font is off\n\nlets use Proxima Nova Semibold",
            ],
            cwd=ROOT,
        )
        current = self.cwd / "current.json"
        current.write_text(
            json.dumps(
                [
                    {"id": "c1", "text": "caption font is off\n\nlets use Proxima Nova Semibold"},
                    {"id": "c9", "text": "late catch", "source": "agent"},
                ]
            ),
            encoding="utf-8",
        )
        blocked = run(
            ["harvest", "--review", self.review, "--current", str(current)],
            cwd=ROOT,
            check=False,
        )
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("unregistered agent comments", blocked.stderr)

    def test_deadline_bulk_delete_does_not_poison_stats(self):
        run(
            [
                "register",
                "--review",
                self.review,
                "--comment-id",
                "c1",
                "--timestamp",
                "0:04",
                "--text",
                "digital zoom on the product\n\nlets hold a static frame",
            ],
            cwd=ROOT,
        )
        current = self.cwd / "current.json"
        current.write_text("[]", encoding="utf-8")
        held = run(["harvest", "--review", self.review, "--current", str(current)], cwd=ROOT)
        self.assertIn("deadline", held.stdout)
        run(
            ["exclude", "--review", self.review, "--reason", "deadline_bulk_delete"],
            cwd=ROOT,
        )
        skipped = run(["harvest", "--review", self.review, "--current", str(current)], cwd=ROOT)
        self.assertIn("excluded", skipped.stdout)
        stats = json.loads(run(["stats"], cwd=ROOT).stdout)
        self.assertGreaterEqual(stats["excluded"], 1)

    def test_privacy_check_on_repo_docs(self):
        checked = run(["privacy-check"], cwd=ROOT)
        self.assertEqual(checked.returncode, 0)


if __name__ == "__main__":
    unittest.main()
