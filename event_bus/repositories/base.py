from typing import Protocol, List, Optional

from event_bus.domain.models import (
    EventEnvelope,
    EventPublicationReceipt,
    EventReplayRecord,
    EventSchema,
    EventSubscription,
)


class EventRepository(Protocol):
    def save_schema(self, schema: EventSchema) -> None:
        ...

    def list_schemas(self) -> List[EventSchema]:
        ...

    def get_schema(self, schema_id: str) -> Optional[EventSchema]:
        ...

    def get_schema_by_name_version(self, name: str, version: str) -> Optional[EventSchema]:
        ...

    def save_event(self, envelope: EventEnvelope) -> None:
        ...

    def get_event(self, event_id: str) -> Optional[EventEnvelope]:
        ...

    def list_events(self) -> List[EventEnvelope]:
        ...

    def has_event(self, event_id: str) -> bool:
        ...

    def save_subscription(self, subscription: EventSubscription) -> None:
        ...

    def list_subscriptions(self) -> List[EventSubscription]:
        ...

    def save_receipt(self, receipt: EventPublicationReceipt) -> None:
        ...

    def get_receipt(self, event_id: str) -> Optional[EventPublicationReceipt]:
        ...

    def save_replay(self, record: EventReplayRecord) -> None:
        ...

    def list_replays(self) -> List[EventReplayRecord]:
        ...

    def get_replay(self, replay_id: str) -> Optional[EventReplayRecord]:
        ...
