from typing import List

from event_bus.domain.models import EventEnvelope, EventPublicationReceipt, EventReplayRecord
from event_bus.repositories.base import EventRepository


class EventQueryService:
    def __init__(self, repository: EventRepository):
        self._repo = repository

    def list_events(self) -> List[EventEnvelope]:
        return self._repo.list_events()

    def get_event(self, event_id: str) -> EventEnvelope | None:
        return self._repo.get_event(event_id)

    def list_replays(self) -> List[EventReplayRecord]:
        return self._repo.list_replays()

    def get_replay(self, replay_id: str) -> EventReplayRecord | None:
        return self._repo.get_replay(replay_id)

    def get_receipt(self, event_id: str) -> EventPublicationReceipt | None:
        return self._repo.get_receipt(event_id)
