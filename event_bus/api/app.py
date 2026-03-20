from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from event_bus.domain.models import (
    CorrelationContext,
    EventEnvelope,
    EventPayloadRef,
    ProvenanceRef,
    PublicationRequest,
)
from event_bus.pubsub.manager import PubSubManager
from event_bus.repositories.sqlite_store import SQLiteEventRepository
from event_bus.services.demo import seed_demo
from event_bus.services.event_query_service import EventQueryService
from event_bus.services.publication_service import PublicationService
from event_bus.services.replay_service import ReplayService
from event_bus.services.schema_service import SchemaService
from event_bus.services.subscription_service import SubscriptionService

app = FastAPI(title="null-event-bus")

data_dir = Path("data")
repo = SQLiteEventRepository(data_dir / "event_bus.db")
pubsub = PubSubManager()

schema_service = SchemaService(repo)
subscription_service = SubscriptionService(repo, pubsub)
publication_service = PublicationService(repo, schema_service, pubsub)
event_query_service = EventQueryService(repo)
replay_service = ReplayService(repo)


class SchemaCreate(BaseModel):
    name: str
    version: str
    definition: dict
    description: str | None = None


class SubscriptionCreate(BaseModel):
    name: str
    schema_id: str
    subscriber: str


class PublishEventRequest(BaseModel):
    schema_id: str
    payload: dict
    correlation: CorrelationContext
    provenance: ProvenanceRef
    payload_ref: EventPayloadRef | None = None
    id: str | None = None


@app.on_event("startup")
def on_startup() -> None:
    demo_enabled = os.getenv("NULL_EVENT_BUS_DEMO", "false").lower()
    if demo_enabled in {"1", "true", "yes"}:
        seed_demo(schema_service, publication_service, subscription_service, replay_service)


@app.post("/api/publish")
def publish_event(payload: PublishEventRequest) -> dict:
    try:
        request = PublicationRequest(
            schema_id=payload.schema_id,
            payload=payload.payload,
            payload_ref=payload.payload_ref,
            provenance=payload.provenance,
            correlation=payload.correlation,
            id=payload.id,
        )
        envelope, receipt, outcomes = publication_service.publish_request(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"receipt": receipt.dict(), "outcomes": [outcome.dict() for outcome in outcomes], "event": envelope.dict()}
