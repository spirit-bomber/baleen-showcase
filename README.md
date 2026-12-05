# Baleen · Engineering Showcase

Baleen is an event-driven trading systems project. This repository demonstrates the infrastructure that records activity, rebuilds state after a replay, and checks the result against a reference snapshot. The demo is a small implementation built for review using fictional events.

## Run the demo

With Python 3.10 or newer, run:

```sh
python3 demo.py
```

The fixture sends a duplicate and delivers one event ahead of an earlier revision. The demo records each event once, rebuilds the latest state for each record, and reports whether it matches the expected snapshot. It runs offline with Python's standard library.

To see how a retry behaves across separate runs, use the same SQLite file twice:

```sh
python3 demo.py --db showcase.sqlite
python3 demo.py --db showcase.sqlite
```

## Architecture

```mermaid
flowchart LR
    A[Synthetic event feed] --> B[(SQLite event journal)]
    B --> C[Replay by record revision]
    C --> D[Reconciliation]
    E[Reference snapshot] --> D
```

The journal uses event IDs to make delivery retries idempotent. Reusing an ID with a different payload raises an error. Per-record revisions determine the latest state even when events arrive out of order. Reconciliation compares that state with a separately declared snapshot and exits with a failure code when they differ.

## Private components

| Component | Showcase placeholder |
| --- | --- |
| Signal research and selection | The fixture supplies a fictional signal lifecycle. |
| Order execution and risk controls | The demo receives prewritten state changes through the event journal. |
| Production infrastructure and reporting | The demo uses a local database and a synthetic reference snapshot. |

Start with [demo.py](demo.py) for the implementation and [fixture.json](fixture.json) for the data.
