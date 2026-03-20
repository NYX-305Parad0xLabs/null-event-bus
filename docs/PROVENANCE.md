# Provenance Model

Provenance metadata tracks who produced an event, where it originated, and what contextual tags are important for downstream trust decisions.

## ProvenanceRef

Fields recorded on every envelope:

| Field | Description |
| --- | --- |
| `actor` | Identifier for the individual or service that created the event. |
| `source` | Logical system or subsystem where the event originated. |
| `timestamp` | UTC time recorded when the envelope was constructed. |
| `metadata` | Key/value map for tags such as deployment, workspace, or policy hints. |

Provenance entries are persisted with the envelope JSON so you can audit every event during replay.

## CorrelationContext

`CorrelationContext` preserves distributed tracing information:

- `correlation_id`: groups events that belong to the same business transaction.
- `trace_id`: identifies the current execution path within that transaction.
- `parent_id`: optional pointer to an upstream trace segment.
- `metadata`: reserved for service-specific tags (for example, workflow steps or team IDs).

By combining provenance and correlation you can trace an event back to the responsible actor, workspace, and workflow stage.
