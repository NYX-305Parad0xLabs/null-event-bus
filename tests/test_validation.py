from uuid import uuid4

import pytest

from event_bus.domain.models import (
    CorrelationContext,
    EventEnvelope,
    EventPayloadRef,
    EventSchema,
    ProvenanceRef,
)
from event_bus.validation.envelope import EnvelopeValidationError, validate_envelope


def _make_schema() -> EventSchema:
    return EventSchema(
        id=str(uuid4()),
        name="envelope.test",
        version="v1",
        description="test",
        definition={
            "type": "object",
            "required": ["required_field"],
            "properties": {"required_field": {"type": "string"}},
        },
    )


def _make_envelope(schema: EventSchema) -> EventEnvelope:
    return EventEnvelope(
        id=str(uuid4()),
        schema_id=schema.id,
        payload={"required_field": "value"},
        payload_ref=EventPayloadRef(url=None, checksum=None),
        provenance=ProvenanceRef(actor="actor", source="test"),
        correlation=CorrelationContext(correlation_id=str(uuid4()), trace_id=str(uuid4())),
    )


def test_validate_envelope_missing_field():
    schema = _make_schema()
    envelope = _make_envelope(schema)
    envelope.payload.pop("required_field")

    with pytest.raises(EnvelopeValidationError):
        validate_envelope(envelope, schema)


def test_validate_envelope_unknown_fields():
    schema = _make_schema()
    envelope = _make_envelope(schema)
    envelope.payload["extra"] = "oops"

    with pytest.raises(EnvelopeValidationError):
        validate_envelope(envelope, schema)
