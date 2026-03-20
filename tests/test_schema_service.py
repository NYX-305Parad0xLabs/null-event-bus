from event_bus.domain.models import EventSchema
from event_bus.services.schema_service import SchemaService


def test_schema_registration_deduplication(schema_service: SchemaService):
    first = schema_service.register_schema(
        name="ops.event",
        version="v1",
        definition={"type": "object", "properties": {"field": {"type": "string"}}},
    )
    second = schema_service.register_schema(
        name="ops.event",
        version="v1",
        definition={"type": "object", "properties": {"field": {"type": "string"}}},
    )

    assert isinstance(first, EventSchema)
    assert first.id == second.id
    assert len(schema_service.list_schemas()) == 1
