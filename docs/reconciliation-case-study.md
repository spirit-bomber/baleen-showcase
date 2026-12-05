# Recovering a missing lifecycle update

The synthetic feed records a position, and a separate snapshot later reports that it has settled. The journal still shows it as recorded because the original batch is missing the settlement update. Replaying the same batch reproduces the mismatch.

## Reproduce the discrepancy

From the repository root, start with a fresh file named `recovery.sqlite`.

```sh
python3 demo.py --db recovery.sqlite --fixture fixtures/incomplete.json
```

The command exits with status `1`. The report shows the affected record and both states.

```json
{
  "mismatched": {
    "demo-coral": {"actual": "recorded", "expected": "settled"}
  },
  "missing": {},
  "unexpected": {}
}
```

## Apply the backfill

```sh
python3 demo.py --db recovery.sqlite --fixture fixtures/backfill.json
```

The backfill supplies the missing revision. Replay now matches the reference snapshot and the command exits successfully. Running the backfill again skips the duplicate and produces the same state.

This case demonstrates why checking delivery retries and checking completeness are separate operations. The replay can preserve every event it received while an independent comparison still detects an update it never received.
