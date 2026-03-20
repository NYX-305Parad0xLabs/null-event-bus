# null-event-bus

Local-first event contract and dispatcher for the Parad0x ecosystem.

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -e .
uvicorn event_bus.api.app:app --reload
```

Set `NULL_EVENT_BUS_DEMO=false` to skip the seeded schema/event in production.

## API surface

| Method | Path | Description |
| --- | --- | --- |
| `POST /api/schemas` | | register a JSON schema by name and version |
| `GET /api/schemas` | | list registered schemas (latest first) |
| `GET /api/schemas/{schema_id}` | | fetch a schema definition |
| `POST /api/subscribe` | | register a subscriber for a schema |
| `GET /api/subscriptions` | | list subscribers |
| `POST /api/publish` | | publish an envelope (validated against a schema) |
| `GET /api/events` | | list published events (newest first) |
| `GET /api/events/{event_id}` | | fetch a single envelope |
| `GET /api/replay` | | list replay records with fingerprints |
| `GET /api/replay/{replay_id}` | | fetch a replay record |

## Testing

```powershell
py -3 -m pytest
```

Tests cover envelope validation, deterministic serialization, schema deduplication, replay fingerprint stability, and replay/event queries. SQLite and in-memory repositories are exercised through fixtures.

## Architecture highlights

- canonical `EventEnvelope` + `EventSchema` are defined in `event_bus/domain/models.py`
- `PublicationService` validates envelopes, persists deterministic JSON, issues publication receipts rich with per-subscription `DeliveryOutcome` records, and delivers them through an in-process `PubSubManager` so published events carry evidence about who actually received or skipped the message.
- `ReplayService` hashes the canonical envelope payload (sorted keys + stable serialization) so replay fingerprints are stable across runs
- `seed_demo` registers the `operator.event` schema once and publishes a fixed demo event/replay for local development
- schemas, events, receipts, subscriptions, and replays persist inside `data/event_bus.db` via `SQLiteEventRepository`, while `InMemoryEventRepository` makes fast tests possible

`EventPublicationReceipt` now stores explicit `DeliveryOutcome` entries per subscription, each marked as `delivered`, `failed`, or `skipped` (with optional error/ reason data), so subscribers that raise never kill the publication while replays and exports can cite real delivery evidence.

## Integration notes

- `null-policy-engine` can emit policy decisions through the bus to enrich `ProvenanceRef` and `CorrelationContext`
- `null-audit-ledger` can subscribe to critical schemas and persist append-only audit trails
- `null-observatory` and `null-marketplace` can publish telemetry/events here for correlation with observability dashboards
- `null-sim-lab` can replay envelope fingerprints when it needs deterministic inputs for simulation runs

## Demo vs production

- By default `NULL_EVENT_BUS_DEMO` is **false** so the API bootstraps with an empty bus. Set it to `true` (or run `python scripts/bootstrap_demo.py`) on your local machine when you need the seeded `operator.event` + demo subscriber.
- All runtime data lives inside `data/event_bus.db`; keep that directory writable and be prepared to delete it if you want to reset the bus after demos.
- The `scripts/path_scan.py` helper (and the CI workflow) fails if any tracked file hardcodes `C:\\Users\\`, `/Users/<name>`, or `/home/<name>`, keeping the codebase focused on environment-agnostic local storage.

## Persistence

Schemas, events, subscriptions, receipts, and replay records are persisted inside `data/event_bus.db` via `SQLiteEventRepository`.

## Trust hygiene & limitations

- The CI workflow is intentionally minimal: it upgrades pip, installs `[dev]` extras, runs `ruff`, `mypy`, the path scan, and `pytest`.
- There is no production update infra, no signer, and no remote broker; this project is local-first and manual packaged verification (tray, Steam callbacks, GameFix captures) is still required before you call it a packaged release.
- Path leakage is guarded by `scripts/path_scan.py`, and the repository avoids machine-specific defaults so every deployment uses the configured `data/` footprint only.
