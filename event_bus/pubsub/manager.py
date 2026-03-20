from typing import Callable, Dict, List, Optional

from event_bus.domain.models import DeliveryOutcome, DeliveryStatus, EventEnvelope, EventSubscription

SubscriberCallback = Callable[[EventEnvelope], None]


class PubSubManager:
    def __init__(self):
        self._subscriptions: Dict[str, List[EventSubscription]] = {}
        self._callbacks: Dict[str, SubscriberCallback] = {}

    def register_subscription(
        self,
        subscription: EventSubscription,
        callback: SubscriberCallback | None,
    ) -> None:
        self._subscriptions.setdefault(subscription.schema_id, []).append(subscription)
        if callback and subscription.active:
            self._callbacks[subscription.id] = callback

    def publish(self, envelope: EventEnvelope) -> List[DeliveryOutcome]:
        outcomes: List[DeliveryOutcome] = []
        for subscription in self._subscriptions.get(envelope.schema_id, []):
            callback = self._callbacks.get(subscription.id)
            if not subscription.active:
                outcomes.append(
                    DeliveryOutcome(
                        subscription_id=subscription.id,
                        subscriber=subscription.subscriber,
                        status=DeliveryStatus.SKIPPED,
                        reason="inactive",
                    )
                )
                continue
            if not callback:
                outcomes.append(
                    DeliveryOutcome(
                        subscription_id=subscription.id,
                        subscriber=subscription.subscriber,
                        status=DeliveryStatus.SKIPPED,
                        reason="missing-callback",
                    )
                )
                continue
            try:
                callback(envelope)
                outcomes.append(
                    DeliveryOutcome(
                        subscription_id=subscription.id,
                        subscriber=subscription.subscriber,
                        status=DeliveryStatus.DELIVERED,
                    )
                )
            except Exception as exc:
                outcomes.append(
                    DeliveryOutcome(
                        subscription_id=subscription.id,
                        subscriber=subscription.subscriber,
                        status=DeliveryStatus.FAILED,
                        error=str(exc),
                    )
                )
        return outcomes
