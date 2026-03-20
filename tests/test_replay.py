from uuid import uuid4

from event_bus.domain.models import (
    CorrelationContext,
    DeliveryStatus,
    EventEnvelope,
    EventPayloadRef,
    ProvenanceRef,
)
from event_bus.services.publication_service import PublicationService
from event_bus.services.replay_service import ReplayService
from event_bus.services.schema_service import SchemaService


def test_replay_links_to_event(
    schema_service: SchemaService,
    publication_service: PublicationService,
    replay_service: ReplayService,
): 
    schema = schema_service.register_schema(
        name="run.event",
        version="v1",
        definition={
            "type": "object",
            "required": ["item"],
            "properties": {"item": {"type": "string"}},
        },
    )

    envelope = EventEnvelope(
        id=str(uuid4()),
        schema_id=schema.id,
        payload={"item": "value"},
        payload_ref=EventPayloadRef(url=None, checksum=None),
        provenance=ProvenanceRef(actor="runner", source="pytest"),
        correlation=CorrelationContext(correlation_id=str(uuid4()), trace_id=str(uuid4())),
    )

    _, _ = publication_service.publish(envelope)
    record = replay_service.create_replay(event_id=envelope.id, requested_by="tester", reason="replay")

    assert record.event_id == envelope.id
    assert replay_service.get_replay(record.replay_id) is not None


def test_replay_records_actual_delivery_outcomes(
    schema_service: SchemaService,
    subscription_service,
    publication_service: PublicationService,
    replay_service: ReplayService,
):
    schema = schema_service.register_schema(
        name="replay.event",
        version="v1",
        definition={
            "type": "object",
            "required": ["item"],
            "properties": {"item": {"type": "string"}},
        },
    )

    def successful(_):
        return None

    def failing(_):
        raise RuntimeError("boom")

    subscription_service.subscribe(
        name="success", schema_id=schema.id, subscriber="good", callback=successful
    )
    subscription_service.subscribe(
        name="failure", schema_id=schema.id, subscriber="bad", callback=failing
    )

    envelope = EventEnvelope(
        id=str(uuid4()),
        schema_id=schema.id,
        payload={"item": "value"},
        payload_ref=EventPayloadRef(url=None, checksum=None),
        provenance=ProvenanceRef(actor="runner", source="pytest"),
        correlation=CorrelationContext(correlation_id=str(uuid4()), trace_id=str(uuid4())),
    )

    receipt, outcomes = publication_service.publish(envelope)
    assert len(outcomes) == 2
    assert any(out.status == DeliveryStatus.FAILED for out in outcomes)
    record = replay_service.create_replay(
        event_id=envelope.id, requested_by="tester", reason="deterministic"
    )

    assert record.delivery_outcomes == receipt.outcomes
    assert any(out.status == DeliveryStatus.FAILED for out in record.delivery_outcomes)
