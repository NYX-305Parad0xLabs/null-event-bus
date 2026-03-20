from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional

from event_bus.domain.models import (
    EventEnvelope,
    EventPublicationReceipt,
    EventReplayRecord,
    EventSchema,
    EventSubscription,
)
from event_bus.repositories.base import EventRepository


class InMemoryEventRepository(EventRepository):
    def __init__(self) -> None:
        self._schemas: Dict[str, EventSchema] = {}
        self._events: Dict[str, EventEnvelope] = {}
        self._event_order: List[str] = []
        self._subscriptions: Dict[str, EventSubscription] = {}
        self._receipts: Dict[str, EventPublicationReceipt] = {}
        self._replays: Dict[str, EventReplayRecord] = {}

    def save_schema(self, schema: EventSchema) -> None:
        self._schemas[schema.id] = schema

    def list_schemas(self) -> List[EventSchema]:
        return list(self._schemas.values())

    def get_schema(self, schema_id: str) -> Optional[EventSchema]:
        return self._schemas.get(schema_id)

    def get_schema_by_name_version(self, name: str, version: str) -> Optional[EventSchema]:
        for schema in self._schemas.values():
            if schema.name == name and schema.version == version:
                return schema
        return None

    def save_event(self, envelope: EventEnvelope) -> None:
        if envelope.id not in self._event_order:
            self._event_order.append(envelope.id)
        self._events[envelope.id] = envelope

    def get_event(self, event_id: str) -> Optional[EventEnvelope]:
        return self._events.get(event_id)

    def list_events(self) -> List[EventEnvelope]:
        events = [self._events[event_id] for event_id in self._event_order]
        return sorted(events, key=lambda event: event.published_at or datetime.max, reverse=True)

    def has_event(self, event_id: str) -> bool:
        return event_id in self._events

    def save_subscription(self, subscription: EventSubscription) -> None:
        self._subscriptions[subscription.id] = subscription

    def list_subscriptions(self) -> List[EventSubscription]:
        return list(self._subscriptions.values())

    def save_receipt(self, receipt: EventPublicationReceipt) -> None:
        self._receipts[receipt.event_id] = receipt

    def get_receipt(self, event_id: str) -> Optional[EventPublicationReceipt]:
        return self._receipts.get(event_id)

    def save_replay(self, record: EventReplayRecord) -> None:
        self._replays[record.replay_id] = record

    def list_replays(self) -> List[EventReplayRecord]:
        return list(self._replays.values())

    def get_replay(self, replay_id: str) -> Optional[EventReplayRecord]:
        return self._replays.get(replay_id)
