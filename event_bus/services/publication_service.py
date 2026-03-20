from datetime import datetime, timezone
from typing import List, Tuple
from uuid import uuid4

from event_bus.domain.models import (
    EventEnvelope,
    EventPublicationReceipt,
    DeliveryOutcome,
    DeliveryStatus,
    PublicationRequest,
)
from event_bus.pubsub.manager import PubSubManager
from event_bus.repositories.base import EventRepository
from event_bus.services.schema_service import SchemaService
from event_bus.validation.envelope import validate_envelope


class PublicationService:
    def __init__(
        self,
        repository: EventRepository,
        schema_service: SchemaService,
        pubsub: PubSubManager,
    ):
        self._repo = repository
        self._schema_service = schema_service
        self._pubsub = pubsub

    def publish_request(
        self, request: PublicationRequest
    ) -> tuple[EventEnvelope, EventPublicationReceipt, List[DeliveryOutcome]]:
        envelope = EventEnvelope(
            id=request.id or str(uuid4()),
            schema_id=request.schema_id,
            payload=request.payload,
            payload_ref=request.payload_ref,
            provenance=request.provenance,
            correlation=request.correlation,
        )
        receipt, outcomes = self.publish(envelope)
        return envelope, receipt, outcomes

    def publish(self, envelope: EventEnvelope) -> tuple[EventPublicationReceipt, List[DeliveryOutcome]]:
        if self._repo.has_event(envelope.id):
            raise ValueError(f"Event {envelope.id} already published")
        schema = self._schema_service.get_schema(envelope.schema_id)
        validate_envelope(envelope, schema)
        envelope.published_at = datetime.now(timezone.utc)
        self._repo.save_event(envelope)
        outcomes = self._pubsub.publish(envelope)
        receipt = EventPublicationReceipt(
            event_id=envelope.id,
            status="published",
            delivered=[out.subscriber for out in outcomes if out.status == DeliveryStatus.DELIVERED],
            failed=[out.subscriber for out in outcomes if out.status == DeliveryStatus.FAILED],
            skipped=[out.subscriber for out in outcomes if out.status == DeliveryStatus.SKIPPED],
            outcomes=outcomes,
            published_at=envelope.published_at,
        )
        self._repo.save_receipt(receipt)
        return receipt, outcomes

    def list_events(self) -> List[EventEnvelope]:
        return self._repo.list_events()

    def get_event(self, event_id: str) -> EventEnvelope | None:
        return self._repo.get_event(event_id)

    def get_receipt(self, event_id: str) -> EventPublicationReceipt | None:
        return self._repo.get_receipt(event_id)
