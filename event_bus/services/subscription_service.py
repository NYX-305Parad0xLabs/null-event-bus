from uuid import uuid4
from typing import Callable, List

from event_bus.domain.models import EventSubscription
from event_bus.repositories.base import EventRepository
from event_bus.pubsub.manager import PubSubManager

SubscriberCallback = Callable[["event_bus.domain.models.EventEnvelope"], None]


class SubscriptionService:
    def __init__(self, repository: EventRepository, pubsub: PubSubManager):
        self._repo = repository
        self._pubsub = pubsub

    def subscribe(
        self,
        name: str,
        schema_id: str,
        subscriber: str,
        callback: SubscriberCallback | None = None,
        active: bool = True,
    ) -> EventSubscription:
        subscription = EventSubscription(
            id=str(uuid4()),
            name=name,
            schema_id=schema_id,
            subscriber=subscriber,
            active=active,
        )
        self._repo.save_subscription(subscription)
        self._pubsub.register_subscription(subscription, callback)
        return subscription

    def list_subscriptions(self) -> List[EventSubscription]:
        return self._repo.list_subscriptions()
