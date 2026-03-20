# Architecture

`null-event-bus` is intentionally local-first. It couples a lightweight SQLite-backed store (with an in-memory alternative for tests) and an in-process dispatcher so envelope, schema, subscription, and replay concepts stay explicit but portable.

## Layers

1. **Domain** (`event_bus/domain`) â€” Typed Pydantic models describe schema definitions, canonical envelopes, subscriptions, receipts, and replay records.
2. **Validation** (`event_bus/validation`) â€” `validate_envelope` checks schema definitions and enforces `required` / `properties` rules before the publication layer persists anything.
3. **Repository** (`event_bus/repositories`) â€” `EventRepository` defines the interface while `SQLiteEventRepository` and `InMemoryEventRepository` persist schemas, events, subscriptions, receipts, and replays deterministically (JSON stored with sorted keys, canonical dumps, and stable timestamps).
4. **Services** (`event_bus/services`)
   - `SchemaService` registers schemas and keeps name/version lookups deterministic so identical definitions re-use the same record.
   - `PublicationService` validates envelopes, persists deterministic JSON, issues receipts that record explicit per-subscription `DeliveryOutcome` entries (delivered/failed/skipped with optional error metadata), and routes delivery through the pub/sub manager.
   - `SubscriptionService` registers subscribers, stores metadata, and wires callbacks into the dispatcher.
   - `EventQueryService` exposes read-only access to events, receipts, and replay records without mutating state.
   - `ReplayService` derives deterministic fingerprints from stored envelopes, persists replay history, and copies the delivery outcomes emitted during the original publication so replay records double as exportable evidence.
   - `seed_demo` wires a demo schema, subscription, event, and replay for fast local testing without duplicating entries on restart.
5. **Pub/Sub** (`event_bus/pubsub/manager.py`) â€” A tiny dispatcher maps schema IDs to subscriber callbacks and tracks delivery targets for receipts.
6. **API** (`event_bus/api/app.py`) â€” FastAPI exposes schema registration, subscriptions, publishing, event listing, and replay introspection while the route handlers remain thin wrappers around services.

## Delivery evidence

Receipts capture `DeliveryOutcome` entries stamped with `DeliveryStatus` (delivered, failed, skipped) plus optional reasons when callbacks are inactive or missing. The dispatcher keeps failures isolated so one broken subscriber only generates a `failed` outcome while other subscribers stay healthy. Replay records persist the literal outcomes stored in the receipt rather than guessing how many subscribers existed, keeping export payloads deterministic across restarts.

## Persistence & Replay

Everything lands in `data/event_bus.db`. Replay records store event IDs, deterministic fingerprints, requested-by metadata, and reasons so downstream services can rehydrate deterministic histories or feed audit exports.

Seeding is gated by `NULL_EVENT_BUS_DEMO` (set to `false` in production to keep the bus empty until you register schemas explicitly).

## Development hygiene

- Demo seeding is explicit: the env var `NULL_EVENT_BUS_DEMO` is off by default, so you can manually seed with `python scripts/bootstrap_demo.py` or set the flag to `true` before starting the app.
- The `scripts/path_scan.py` regression scan (and CI) guards against hardcoded `C:\Users\`, `/Users/<name>`, or `/home/<name>` paths so runtime configuration keeps relying on the configured `data/event_bus.db` folder.
- Known gaps: no remote broker, signing, or auto-update guarantee yet—callout manual packaged verification (tray, Steam, GameFix) before floating release claims.
