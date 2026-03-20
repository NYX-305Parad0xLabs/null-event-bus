import os
from pathlib import Path

import pytest

from event_bus.pubsub.manager import PubSubManager
from event_bus.repositories.sqlite_store import SQLiteEventRepository
from event_bus.services.publication_service import PublicationService
from event_bus.services.replay_service import ReplayService
from event_bus.services.schema_service import SchemaService
from event_bus.services.subscription_service import SubscriptionService


@pytest.fixture
def repo(tmp_path: Path) -> SQLiteEventRepository:
    return SQLiteEventRepository(tmp_path / "event_bus.db")


@pytest.fixture
def pubsub() -> PubSubManager:
    return PubSubManager()


@pytest.fixture
def schema_service(repo: SQLiteEventRepository) -> SchemaService:
    return SchemaService(repo)


@pytest.fixture
def subscription_service(repo: SQLiteEventRepository, pubsub: PubSubManager) -> SubscriptionService:
    return SubscriptionService(repo, pubsub)


@pytest.fixture
def publication_service(
    repo: SQLiteEventRepository,
    schema_service: SchemaService,
    subscription_service: SubscriptionService,
    pubsub: PubSubManager,
) -> PublicationService:
    return PublicationService(repo, schema_service, pubsub)


@pytest.fixture
def replay_service(repo: SQLiteEventRepository) -> ReplayService:
    return ReplayService(repo)
