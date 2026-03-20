# Event Format

`null-event-bus` enforces a canonical envelope so Parad0x components do not have to reimplement schema, correlation, or provenance plumbing.

## Envelope structure

| Field | Description |
| --- | --- |
| `id` | UUID assigned by the producer. |
| `schema_id` | Identifier of the schema definition that governs the payload. |
| `payload` | JSON object validated against the schema. |
| `payload_ref` | Optional reference to payload blobs (URL, checksum, metadata). |
| `provenance` | `ProvenanceRef` captures actor, source, and metadata. |
| `correlation` | `CorrelationContext` holds trace identifiers and optional parent linkage. |
| `published_at` | UTC timestamp set by `PublicationService` when the envelope is persisted. |

The repository stores the canonical envelope JSON using `model_dump(by_alias=True, exclude_none=True)` and `json.dumps(..., sort_keys=True, default=str)`, ensuring the same serialized bytes are replayed and hashed regardless of insertion order or optional metadata.

## Schema definition

Schemas are JSON objects with the usual keywords:

- `type`: currently fixed to `object`.
- `required`: list of payload fields that must be present.
- `properties`: structural definitions used for validation and documentation.

The seeded schema `operator.event` describes `operator_id`, `action`, and optional `details`. Publication fails if an envelope references an unknown schema or violates the definition, keeping the contract deterministic.
