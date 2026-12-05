# Baleen

**Engineering showcase for an event-driven trading system.**

Baleen separates signal intake, decision-making, execution, and reconciliation. This showcase focuses on the integrity of the event journal. It shows how to reconstruct state after a replay and detect a missing update using an independent reference snapshot.

| Review area | Where to look |
| --- | --- |
| System boundaries and storage choices | [Architecture](docs/architecture.md) |
| Diagnosing and recovering a missing update | [Reconciliation case study](docs/reconciliation-case-study.md) |
| Event replay and reconciliation | [Runnable demo](demo.py) and [synthetic fixture](fixture.json) |
| What happens on retries, conflicts, and failure | [Tests](tests/test_demo.py) |

## Run locally

With Python 3.10 or newer, run:

```sh
python3 demo.py
```

The fixture includes a duplicate delivery and an out-of-order revision. The demo rebuilds the same state from both. It runs offline with Python's standard library. Use a fresh SQLite file to try the [backfill and recovery case](docs/reconciliation-case-study.md).

```sh
python3 -m unittest discover -s tests -v
```

## Demonstrated workflow

```mermaid
flowchart LR
    A[Delivery or backfill fixture] --> B[(SQLite event journal)]
    B --> C[State rebuilt by revision]
    C --> D{Matches reference?}
    E[Expected snapshot] --> D
    D -->|Yes| F[Pass]
    D -->|No| G[Record-level differences]
```

## Private components

| Component | Showcase placeholder |
| --- | --- |
| Signal research and selection | The fixture supplies a fictional signal lifecycle. |
| Order execution and risk controls | The demo receives prewritten state changes through the event journal. |
| Production infrastructure and reporting | The demo uses a local database and a synthetic reference snapshot. |
