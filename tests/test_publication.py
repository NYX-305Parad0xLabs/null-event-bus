import pytest
from uuid import uuid4

from event_bus.domain.models import (
    CorrelationContext,
    DeliveryStatus,
    EventEnvelope,
    EventPayloadRef,
    ProvenanceRef,
    EventSchema,
)
from event_bus.services.event_query_service import EventQueryService
from event_bus.services.publication_service import PublicationService
from event_bus.services.schema_service import SchemaService
from event_bus.services.subscription_service import SubscriptionService


def _make_schema(schema_service: SchemaService) -> EventSchema:
    return schema_service.register_schema(
        name="ops.action",
        version="v1",
        definition={
            "type": "object",
            "required": ["operator_id", "action"],
            "properties": {"operator_id": {"type": "string"}, "action": {"type": "string"}},
        },
    )


def _make_envelope(schema_id: str) -> EventEnvelope:
    return EventEnvelope(
        id=str(uuid4()),
        schema_id=schema_id,
        payload={"operator_id": "op-1", "action": "test"},
        payload_ref=EventPayloadRef(url=None, checksum=None),
        provenance=ProvenanceRef(actor="tester", source="pytest"),
        correlation=CorrelationContext(correlation_id=str(uuid4()), trace_id=str(uuid4())),
    )


def test_publish_produces_receipt(
    schema_service: SchemaService,
    subscription_service: SubscriptionService,
    publication_service: PublicationService,
):
    schema = _make_schema(schema_service)
    subscription_service.subscribe(name="logging", schema_id=schema.id, subscriber="console")
    envelope = _make_envelope(schema.id)

    receipt, _ = publication_service.publish(envelope)

    assert receipt.status == "published"
    assert receipt.event_id == envelope.id
    assert receipt.published_at == envelope.published_at
    stored_event = publication_service.get_event(envelope.id)
    assert stored_event is not None
    assert stored_event.correlation.correlation_id == envelope.correlation.correlation_id


def test_publish_duplicate_event_fails(
    schema_service: SchemaService,
    publication_service: PublicationService,
):
    schema = _make_schema(schema_service)
    envelope = _make_envelope(schema.id)
    publication_service.publish(envelope)

    with pytest.raises(ValueError):
        publication_service.publish(envelope)


def test_publish_with_unknown_schema_raises(
    publication_service: PublicationService,
):
    envelope = EventEnvelope(
        id=str(uuid4()),
        schema_id="missing-schema",
        payload={"operator_id": "op-1", "action": "test"},
        payload_ref=EventPayloadRef(url=None, checksum=None),
        provenance=ProvenanceRef(actor="tester", source="pytest"),
        correlation=CorrelationContext(correlation_id=str(uuid4()), trace_id=str(uuid4())),
    )

    with pytest.raises(ValueError):
        publication_service.publish(envelope)


def test_event_query_service_tables(repo, schema_service: SchemaService, publication_service: PublicationService):
    schema = schema_service.register_schema(
        name="query.event",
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
        provenance=ProvenanceRef(actor="query", source="pytest"),
        correlation=CorrelationContext(correlation_id=str(uuid4()), trace_id=str(uuid4())),
    )
    publication_service.publish(envelope)
    query_service = EventQueryService(repo)

    events = query_service.list_events()
    assert any(event.id == envelope.id for event in events)
    receipt = publication_service.get_receipt(envelope.id)
    assert receipt is not None



def test_handler_failure_isolation(
    schema_service: SchemaService,
    subscription_service: SubscriptionService,
    publication_service: PublicationService,
):
    schema = _make_schema(schema_service)
    def failing(_):
        raise RuntimeError('boom')
    subscription_service.subscribe(name='failing', schema_id=schema.id, subscriber='faulty', callback=failing)
    envelope = _make_envelope(schema.id)
    receipt, outcomes = publication_service.publish(envelope)
    assert 'faulty' in receipt.failed
    assert any(out.status == DeliveryStatus.FAILED for out in outcomes)


def test_zero_subscribers_still_publishes(
    schema_service: SchemaService,
    publication_service: PublicationService,
):
    schema = _make_schema(schema_service)
    envelope = _make_envelope(schema.id)
    receipt, outcomes = publication_service.publish(envelope)
    assert receipt.delivered == []
    assert receipt.failed == []
    assert len(outcomes) == 0


def test_inactive_subscription_is_skipped(
    schema_service: SchemaService,
    subscription_service: SubscriptionService,
    publication_service: PublicationService,
):
    schema = _make_schema(schema_service)
    def callback(_):
        pass
    subscription_service.subscribe(name='inactive', schema_id=schema.id, subscriber='paused', callback=callback, active=False)
    envelope = _make_envelope(schema.id)
    receipt, outcomes = publication_service.publish(envelope)
    assert 'paused' in receipt.skipped
    assert any(out.status == DeliveryStatus.SKIPPED for out in outcomes)
