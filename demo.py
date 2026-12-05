"""Replay and reconcile a synthetic event feed using a local SQLite journal."""

import argparse
from contextlib import closing
from dataclasses import asdict, astuple, dataclass
import json
from pathlib import Path
import sqlite3


@dataclass(frozen=True)
class Event:
    event_id: str
    record_id: str
    revision: int
    state: str


@dataclass(frozen=True)
class SnapshotDiff:
    missing: dict[str, str]
    unexpected: dict[str, str]
    mismatched: dict[str, dict[str, str]]

    @property
    def is_clean(self) -> bool:
        return not (self.missing or self.unexpected or self.mismatched)


def setup(db: sqlite3.Connection) -> None:
    db.execute("""
        CREATE TABLE IF NOT EXISTS journal (
            event_id TEXT PRIMARY KEY NOT NULL,
            record_id TEXT NOT NULL,
            revision INTEGER NOT NULL CHECK (revision > 0),
            state TEXT NOT NULL CHECK (state IN ('observed', 'recorded', 'settled')),
            UNIQUE (record_id, revision)
        )
    """)


def append(db: sqlite3.Connection, event: Event) -> bool:
    payload = astuple(event)
    result = db.execute("""
        INSERT INTO journal (event_id, record_id, revision, state)
        VALUES (?, ?, ?, ?)
        ON CONFLICT (event_id) DO NOTHING
    """, payload)
    if result.rowcount:
        return True

    stored = db.execute("""
        SELECT event_id, record_id, revision, state FROM journal WHERE event_id = ?
    """, (event.event_id,)).fetchone()
    if stored != payload:
        raise ValueError(f"Conflicting payload for event {event.event_id}")
    return False


def snapshot(db: sqlite3.Connection) -> dict[str, str]:
    # Within each record, later revisions replace earlier revisions.
    rows = db.execute("SELECT record_id, state FROM journal ORDER BY record_id, revision")
    return dict(rows)


def reconcile(actual: dict[str, str], expected: dict[str, str]) -> SnapshotDiff:
    return SnapshotDiff(
        missing={key: expected[key] for key in expected.keys() - actual.keys()},
        unexpected={key: actual[key] for key in actual.keys() - expected.keys()},
        mismatched={
            key: {"expected": expected[key], "actual": actual[key]}
            for key in actual.keys() & expected.keys()
            if actual[key] != expected[key]
        },
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=":memory:", help="Optional path to persist the demo journal")
    parser.add_argument(
        "--fixture", type=Path, default=Path(__file__).with_name("fixture.json"),
        help="Synthetic event batch and expected snapshot",
    )
    args = parser.parse_args()
    fixture = json.loads(args.fixture.read_text(encoding="utf-8"))

    with closing(sqlite3.connect(args.db)) as db:
        setup(db)
        with db:
            inserted = sum(append(db, Event(**row)) for row in fixture["events"])
        actual = snapshot(db)

    duplicates = len(fixture["events"]) - inserted
    print(f"Synthetic events recorded: {inserted}. Retries skipped: {duplicates}.")
    print(f"Replayed state: {json.dumps(actual, sort_keys=True)}")
    diff = reconcile(actual, fixture["expected"])
    if not diff.is_clean:
        print(f"Reconciliation failed. Differences: {json.dumps(asdict(diff), sort_keys=True)}")
        return 1
    print("Reconciliation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
