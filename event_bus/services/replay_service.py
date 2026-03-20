import hashlib
import json
from typing import Iterable
from uuid import uuid4

from event_bus.domain.models import DeliveryOutcome, EventEnvelope, EventReplayRecord
from event_bus.repositories.base import EventRepository


class ReplayService:
    def __init__(self, repository: EventRepository):
        self._repo = repository

    def create_replay(
        self,
        event_id: str,
        requested_by: str,
        reason: str | None = None,
        outcomes: Iterable[DeliveryOutcome] | None = None,
    ) -> EventReplayRecord:
        envelope: EventEnvelope | None = self._repo.get_event(event_id)
        if not envelope:
            raise ValueError(f"Event {event_id} not found")
        payload = envelope.model_dump(by_alias=True, exclude_none=True)
        fingerprint = hashlib.sha256(
            json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()
        collected_outcomes: list[DeliveryOutcome] = []
        if outcomes is None:
            receipt = self._repo.get_receipt(event_id)
            if receipt:
                collected_outcomes = receipt.outcomes
        else:
            collected_outcomes = list(outcomes)
        record = EventReplayRecord(
            replay_id=str(uuid4()),
            event_id=event_id,
            requested_by=requested_by,
            fingerprint=fingerprint,
            reason=reason,
            delivery_outcomes=collected_outcomes,
        )
        self._repo.save_replay(record)
        return record

    def list_replays(self) -> list[EventReplayRecord]:
        return self._repo.list_replays()

    def get_replay(self, replay_id: str) -> EventReplayRecord | None:
        return self._repo.get_replay(replay_id)
