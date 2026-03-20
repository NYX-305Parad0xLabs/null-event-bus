from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from enum import Enum

from pydantic import BaseModel, Field


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ProvenanceRef(BaseModel):
    actor: str
    source: str
    timestamp: datetime = Field(default_factory=_utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CorrelationContext(BaseModel):
    correlation_id: str
    trace_id: str
    parent_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class EventPayloadRef(BaseModel):
    url: Optional[str] = None
    checksum: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class EventSchema(BaseModel):
    id: str
    name: str
    description: Optional[str]
    version: str
    definition: Dict[str, Any]
    created_at: datetime = Field(default_factory=_utcnow)


class EventEnvelope(BaseModel):
    id: str
    schema_id: str
    payload: Dict[str, Any]
    payload_ref: Optional[EventPayloadRef]
    provenance: ProvenanceRef
    correlation: CorrelationContext
    published_at: Optional[datetime] = None


class EventSubscription(BaseModel):
    id: str
    name: str
    schema_id: str
    subscriber: str
    active: bool = True
    created_at: datetime = Field(default_factory=_utcnow)


class DeliveryStatus(str, Enum):
    DELIVERED = "delivered"
    FAILED = "failed"
    SKIPPED = "skipped"


class DeliveryOutcome(BaseModel):
    subscription_id: str
    subscriber: str
    status: DeliveryStatus
    error: str | None = None
    reason: str | None = None


class EventPublicationReceipt(BaseModel):
    event_id: str
    published_at: datetime = Field(default_factory=_utcnow)
    status: str
    delivered: List[str] = Field(default_factory=list)
    failed: List[str] = Field(default_factory=list)
    skipped: List[str] = Field(default_factory=list)
    outcomes: List[DeliveryOutcome] = Field(default_factory=list)


class EventReplayRecord(BaseModel):
    replay_id: str
    event_id: str
    requested_by: str
    replayed_at: datetime = Field(default_factory=_utcnow)
    fingerprint: Optional[str]
    reason: Optional[str]
    delivery_outcomes: List[DeliveryOutcome] = Field(default_factory=list)


class PublicationRequest(BaseModel):
    schema_id: str
    payload: Dict[str, Any]
    correlation: CorrelationContext
    provenance: ProvenanceRef
    payload_ref: EventPayloadRef | None = None
    id: Optional[str] = None
