from uuid import uuid4
from typing import Any, Dict, List

from event_bus.domain.models import EventSchema
from event_bus.repositories.base import EventRepository


class SchemaService:
    def __init__(self, repository: EventRepository):
        self._repo = repository

    def register_schema(
        self,
        name: str,
        version: str,
        definition: Dict[str, Any],
        description: str | None = None,
    ) -> EventSchema:
        existing = self._repo.get_schema_by_name_version(name, version)
        if existing:
            return existing
        schema = EventSchema(
            id=str(uuid4()),
            name=name,
            version=version,
            definition=definition,
            description=description,
        )
        self._repo.save_schema(schema)
        return schema

    def list_schemas(self) -> List[EventSchema]:
        return self._repo.list_schemas()

    def get_schema(self, schema_id: str) -> EventSchema:
        schema = self._repo.get_schema(schema_id)
        if not schema:
            raise ValueError(f"Schema {schema_id} not found")
        return schema

    def find_schema_by_name_version(self, name: str, version: str) -> EventSchema | None:
        return self._repo.get_schema_by_name_version(name, version)
