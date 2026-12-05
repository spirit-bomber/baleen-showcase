# Architecture

## System boundaries

```mermaid
flowchart LR
    I[Event intake] --> S[Private signal policy]
    S --> E[Private execution and risk controls]
    E --> J[Event journal]
    U[State updates and backfills] --> J
    J --> R[Rebuilt state]
    R --> C[Reconciliation]
    F[Independent state snapshot] --> C
```

The showcase implements the journal, replay, and comparison. Fixture files stand in for incoming events and the reference snapshot. The diagram describes responsibilities at a high level.

## Journal contract

| Field | Purpose |
| --- | --- |
| Event ID | Identifies a delivery across retries. The same ID must always carry the same payload. |
| Record ID | Groups revisions for one record. |
| Revision | Orders complete state updates for a record independently of arrival order. |
| State | A fictional lifecycle value used by the demo. |

An event ID can be recorded once. A record can have only one event at each revision. An exact retry is skipped, and a conflicting ID or revision fails the batch. Each batch is committed in one SQLite transaction so a conflict rolls back any earlier writes from the same batch.

## Replay and reconciliation

The journal preserves the events. Replay derives the current view by taking the latest revision of each record. Since each update contains a complete state, the replay can process revisions in arrival-independent order. A reconciliation report distinguishes missing records, unexpected records, and records whose current state differs from the reference.

Rebuilding the view reads the whole journal. That keeps this demo easy to inspect. For a larger history, a checkpointed projection could reduce replay work while preserving the journal as the source for recovery and audit.

The journal can enforce identity and ordering. Completeness is checked against the independent snapshot. The [recovery case](reconciliation-case-study.md) shows a structurally valid journal that is still missing an update.
