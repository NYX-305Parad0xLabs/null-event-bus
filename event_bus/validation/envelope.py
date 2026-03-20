from typing import Dict, List

from event_bus.domain.models import EventEnvelope, EventSchema

class EnvelopeValidationError(ValueError):
    pass


def validate_envelope(envelope: EventEnvelope, schema: EventSchema) -> None:
    definition: Dict = schema.definition
    if definition.get("type") and definition["type"] != "object":
        raise EnvelopeValidationError("Schema definition must be an object")

    required: List[str] = definition.get("required", [])
    missing = [key for key in required if key not in envelope.payload]
    if missing:
        raise EnvelopeValidationError(f"Missing required payload fields: {missing}")

    properties: Dict = definition.get("properties", {})
    unknown_fields = [key for key in envelope.payload if key not in properties]
    if unknown_fields:
        raise EnvelopeValidationError(f"Unknown payload fields: {unknown_fields}")
