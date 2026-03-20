from pathlib import Path

from event_bus.pubsub.manager import PubSubManager
from event_bus.repositories.sqlite_store import SQLiteEventRepository
from event_bus.services.demo import seed_demo
from event_bus.services.publication_service import PublicationService
from event_bus.services.replay_service import ReplayService
from event_bus.services.schema_service import SchemaService
from event_bus.services.subscription_service import SubscriptionService


def main() -> None:
    data_dir = Path("data")
    repo = SQLiteEventRepository(data_dir / "event_bus.db")
    pubsub = PubSubManager()

    schema_service = SchemaService(repo)
    subscription_service = SubscriptionService(repo, pubsub)
    publication_service = PublicationService(repo, schema_service, pubsub)
    replay_service = ReplayService(repo)

    seed_demo(schema_service, publication_service, subscription_service, replay_service)
    print("Demo bootstrap completed. data/event_bus.db is populated with demo event/replay.")


if __name__ == "__main__":
    main()
