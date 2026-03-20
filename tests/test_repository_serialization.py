import hashlib
import json
from uuid import uuid4

from event_bus.domain.models import (
    CorrelationContext,
    EventEnvelope,
    EventPayloadRef,
    ProvenanceRef,
)
from event_bus.pubsub.manager import PubSubManager
from event_bus.services.publication_service import PublicationService
from event_bus.services.replay_service import ReplayService
from event_bus.services.schema_service import SchemaService
from event_bus.repositories.sqlite_store import SQLiteEventRepository


def _publish_event(schema_service: SchemaService, publication_service: PublicationService) -> EventEnvelope:
    schema = schema_service.register_schema(
        name="serialize.event",
        version="v1",
        definition={
            "type": "object",
            "required": ["alpha", "beta"],
            "properties": {"alpha": {"type": "string"}, "beta": {"type": "string"}},
        },
    )
    envelope = EventEnvelope(
        id=str(uuid4()),
        schema_id=schema.id,
        payload={"beta": "second", "alpha": "first"},
        payload_ref=EventPayloadRef(url=None, checksum=None),
        provenance=ProvenanceRef(actor="serializer", source="pytest"),
        correlation=CorrelationContext(correlation_id=str(uuid4()), trace_id=str(uuid4())),
    )
    _, _ = publication_service.publish(envelope)
    return envelope


def test_envelope_serialization_is_canonical(repo, schema_service: SchemaService, publication_service: PublicationService):
    envelope = _publish_event(schema_service, publication_service)
    cursor = repo.conn.execute("SELECT envelope FROM events WHERE id = ?", (envelope.id,))
    stored = cursor.fetchone()[0]
    expected = json.dumps(envelope.model_dump(by_alias=True, exclude_none=True), sort_keys=True, default=str)
    assert stored == expected


def test_replay_fingerprint_is_deterministic(
    repo,
    schema_service: SchemaService,
    publication_service: PublicationService,
    replay_service: ReplayService,
):
    envelope = _publish_event(schema_service, publication_service)
    replay = replay_service.create_replay(event_id=envelope.id, requested_by="fingerprint", reason="stable")
    canonical = json.dumps(envelope.model_dump(by_alias=True, exclude_none=True), sort_keys=True, default=str)
    expected_fingerprint = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    assert replay.fingerprint == expected_fingerprint


def test_replay_outcome_serialization_is_canonical(
    repo,
    schema_service: SchemaService,
    subscription_service,
    publication_service: PublicationService,
    replay_service: ReplayService,
):
    schema = schema_service.register_schema(
        name="serialize.event",
        version="v1",
        definition={
            "type": "object",
            "required": ["alpha", "beta"],
            "properties": {"alpha": {"type": "string"}, "beta": {"type": "string"}},
        },
    )
    def succeed(_):
        return None
    def fail(_):
        raise RuntimeError("boom")

    subscription_service.subscribe(name="ok", schema_id=schema.id, subscriber="good", callback=succeed)
    subscription_service.subscribe(name="bad", schema_id=schema.id, subscriber="bad", callback=fail)

    envelope = EventEnvelope(
        id=str(uuid4()),
        schema_id=schema.id,
        payload={"alpha": "first", "beta": "second"},
        payload_ref=EventPayloadRef(url=None, checksum=None),
        provenance=ProvenanceRef(actor="serializer", source="pytest"),
        correlation=CorrelationContext(correlation_id=str(uuid4()), trace_id=str(uuid4())),
    )
    _, _ = publication_service.publish(envelope)
    record = replay_service.create_replay(event_id=envelope.id, requested_by="serialize", reason="outcomes")

    cursor = repo.conn.execute("SELECT outcomes FROM replays WHERE replay_id = ?", (record.replay_id,))
    row = cursor.fetchone()
    assert row is not None
    expected_outcomes = json.dumps(
        [outcome.model_dump(by_alias=True, exclude_none=True) for outcome in record.delivery_outcomes],
        sort_keys=True,
        default=str,
    )
    assert row["outcomes"] == expected_outcomes



def test_restart_persistence(tmp_path):
    path = tmp_path / "event.db"
    schema_repo = SQLiteEventRepository(path)
    schema = SchemaService(schema_repo)
    pubsub = PubSubManager()
    publication = PublicationService(schema_repo, schema, pubsub)
    envelope = _publish_event(schema, publication)
    schema_repo.conn.close()
    reopened = SQLiteEventRepository(path)
    persisted = reopened.get_event(envelope.id)
    assert persisted is not None
