import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from demo import Event, append, reconcile, setup, snapshot


ROOT = Path(__file__).resolve().parents[1]


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        setup(self.db)

    def test_retries_and_reordered_updates_replay_to_latest_state(self):
        later = Event("later", "record", 2, "settled")
        earlier = Event("earlier", "record", 1, "observed")
        self.assertTrue(append(self.db, later))
        self.assertTrue(append(self.db, earlier))
        self.assertFalse(append(self.db, later))
        self.assertEqual(snapshot(self.db), {"record": "settled"})

    def test_conflicting_event_id_rolls_back_the_batch(self):
        with self.db:
            append(self.db, Event("original", "record", 1, "observed"))
        with self.assertRaisesRegex(ValueError, "Conflicting payload"), self.db:
            append(self.db, Event("new", "other", 1, "observed"))
            append(self.db, Event("original", "record", 1, "settled"))
        self.assertEqual(snapshot(self.db), {"record": "observed"})

    def test_conflicting_revision_rejects_a_different_event(self):
        append(self.db, Event("original", "record", 1, "observed"))
        with self.assertRaises(sqlite3.IntegrityError):
            append(self.db, Event("other-event", "record", 1, "settled"))

    def test_reconciliation_distinguishes_missing_unexpected_and_wrong_state(self):
        diff = reconcile(
            actual={"extra": "observed", "stale": "recorded"},
            expected={"missing": "observed", "stale": "settled"},
        )
        self.assertFalse(diff.is_clean)
        self.assertEqual(diff.missing, {"missing": "observed"})
        self.assertEqual(diff.unexpected, {"extra": "observed"})
        self.assertEqual(diff.mismatched, {"stale": {"actual": "recorded", "expected": "settled"}})
        self.assertTrue(reconcile({}, {}).is_clean)


class RecoveryTests(unittest.TestCase):
    def test_backfill_repairs_a_missing_update_and_can_be_retried(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = Path(directory) / "recovery.sqlite"
            command = [sys.executable, str(ROOT / "demo.py"), "--db", str(journal), "--fixture"]
            incomplete = subprocess.run(
                command + [str(ROOT / "fixtures/incomplete.json")], capture_output=True, text=True,
            )
            self.assertEqual(incomplete.returncode, 1)
            self.assertIn('"demo-coral": {"actual": "recorded", "expected": "settled"}', incomplete.stdout)

            for expected_retry_count in (0, 1):
                backfill = subprocess.run(
                    command + [str(ROOT / "fixtures/backfill.json")], capture_output=True, text=True,
                )
                self.assertEqual(backfill.returncode, 0, backfill.stderr)
                self.assertIn("Reconciliation passed", backfill.stdout)
                self.assertIn(f"Retries skipped: {expected_retry_count}", backfill.stdout)


if __name__ == "__main__":
    unittest.main()
