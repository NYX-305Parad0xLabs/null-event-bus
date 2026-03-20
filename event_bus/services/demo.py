from datetime import datetime, timezone
from uuid import uuid4

from event_bus.domain.models import (
    CorrelationContext,
    EventEnvelope,
    EventPayloadRef,
    ProvenanceRef,
)
from event_bus.services.publication_service import PublicationService
from event_bus.services.replay_service import ReplayService
from event_bus.services.schema_service import SchemaService
from event_bus.services.subscription_service import SubscriptionService


SEED_SCHEMA_NAME = "operator.event"
SEED_SCHEMA_VERSION = "v1"
SEED_EVENT_ID = "seed-operator-event"


def seed_demo(
    schema_service: SchemaService,
    publication_service: PublicationService,
    subscription_service: SubscriptionService,
    replay_service: ReplayService,
) -> None:
    schema = schema_service.find_schema_by_name_version(SEED_SCHEMA_NAME, SEED_SCHEMA_VERSION)
    if not schema:
        schema = schema_service.register_schema(
            name=SEED_SCHEMA_NAME,
            version=SEED_SCHEMA_VERSION,
            description="Demo schema for operator actions",
            definition={
                "type": "object",
                "required": ["operator_id", "action"],
                "properties": {
                    "operator_id": {"type": "string"},
                    "action": {"type": "string"},
                    "details": {"type": "string"},
                },
            },
        )

    if not any(sub.name == "demo-stream" and sub.schema_id == schema.id for sub in subscription_service.list_subscriptions()):
        def demo_callback(envelope: EventEnvelope) -> None:
            print("[demo subscriber]", envelope.id, envelope.payload)

        subscription_service.subscribe(
            name="demo-stream",
            schema_id=schema.id,
            subscriber="demo.console",
            callback=demo_callback,
        )

    if publication_service.get_event(SEED_EVENT_ID):
        return

    envelope = EventEnvelope(
        id=SEED_EVENT_ID,
        schema_id=schema.id,
        payload={"operator_id": "op-123", "action": "workflow.started", "details": "seed event"},
        payload_ref=EventPayloadRef(url=None, checksum=None),
        provenance=ProvenanceRef(actor="demo", source="seed"),
        correlation=CorrelationContext(correlation_id=str(uuid4()), trace_id=str(uuid4()), parent_id=None),
        published_at=datetime.now(timezone.utc),
    )

    _, _, outcomes = publication_service.publish(envelope)
    replay_service.create_replay(envelope.id, requested_by="demo.runner", reason="seed replay", outcomes=outcomes)
    replay_service.create_replay(envelope.id, requested_by="demo.runner", reason="seed replay")
