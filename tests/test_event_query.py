from uuid import uuid4

from event_bus.domain.models import (
    CorrelationContext,
    EventEnvelope,
    EventPayloadRef,
    ProvenanceRef,
)
from event_bus.services.event_query_service import EventQueryService
from event_bus.services.publication_service import PublicationService
from event_bus.services.replay_service import ReplayService
from event_bus.services.schema_service import SchemaService


def test_event_query_includes_replays(
    repo,
    schema_service: SchemaService,
    publication_service: PublicationService,
    replay_service: ReplayService,
):
    schema = schema_service.register_schema(
        name="replay.event",
        version="v1",
        definition={
            "type": "object",
            "required": ["payload"],
            "properties": {"payload": {"type": "string"}},
        },
    )

    envelope = EventEnvelope(
        id=str(uuid4()),
        schema_id=schema.id,
        payload={"payload": "value"},
        payload_ref=EventPayloadRef(url=None, checksum=None),
        provenance=ProvenanceRef(actor="replay", source="pytest"),
        correlation=CorrelationContext(correlation_id=str(uuid4()), trace_id=str(uuid4())),
    )

    _, _ = publication_service.publish(envelope)
    replay_service.create_replay(event_id=envelope.id, requested_by="replayer", reason="test")

    query_service = EventQueryService(repo)
    replays = query_service.list_replays()
    assert any(record.event_id == envelope.id for record in replays)
