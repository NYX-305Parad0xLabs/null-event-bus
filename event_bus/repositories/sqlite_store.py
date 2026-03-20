import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, List, Optional

from event_bus.domain.models import (
    DeliveryOutcome,
    EventEnvelope,
    EventPublicationReceipt,
    EventReplayRecord,
    EventSchema,
    EventSubscription,
)
from event_bus.repositories.base import EventRepository


class SQLiteEventRepository(EventRepository):
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._ensure_tables()

    def _ensure_tables(self) -> None:
        cursor = self.conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS schemas (
                id TEXT PRIMARY KEY,
                name TEXT,
                description TEXT,
                version TEXT,
                definition TEXT,
                created_at TEXT
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id TEXT PRIMARY KEY,
                schema_id TEXT,
                payload TEXT,
                envelope TEXT,
                published_at TEXT
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS subscriptions (
                id TEXT PRIMARY KEY,
                name TEXT,
                schema_id TEXT,
                subscriber TEXT,
                active INTEGER,
                created_at TEXT
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS receipts (
                event_id TEXT PRIMARY KEY,
                content TEXT
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS replays (
                replay_id TEXT PRIMARY KEY,
                event_id TEXT,
                requested_by TEXT,
                replayed_at TEXT,
                fingerprint TEXT,
                reason TEXT,
                outcomes TEXT
            )
            """
        )
        self.conn.commit()

    def save_schema(self, schema: EventSchema) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO schemas VALUES (?, ?, ?, ?, ?, ?)",
            (
                schema.id,
                schema.name,
                schema.description,
                schema.version,
                json.dumps(schema.definition, sort_keys=True),
                schema.created_at.isoformat(),
            ),
        )
        self.conn.commit()

    def list_schemas(self) -> List[EventSchema]:
        cursor = self.conn.execute("SELECT * FROM schemas ORDER BY created_at DESC")
        return [self._row_to_schema(row) for row in cursor]

    def get_schema(self, schema_id: str) -> Optional[EventSchema]:
        row = self.conn.execute("SELECT * FROM schemas WHERE id = ?", (schema_id,)).fetchone()
        if row:
            return self._row_to_schema(row)
        return None

    def get_schema_by_name_version(self, name: str, version: str) -> Optional[EventSchema]:
        row = self.conn.execute(
            "SELECT * FROM schemas WHERE name = ? AND version = ? ORDER BY created_at DESC LIMIT 1",
            (name, version),
        ).fetchone()
        if row:
            return self._row_to_schema(row)
        return None

    def save_event(self, envelope: EventEnvelope) -> None:
        payload_json = json.dumps(envelope.payload, sort_keys=True, default=str)
        envelope_json = self._serialize_envelope(envelope)
        self.conn.execute(
            "INSERT INTO events VALUES (?, ?, ?, ?, ?)",
            (
                envelope.id,
                envelope.schema_id,
                payload_json,
                envelope_json,
                envelope.published_at.isoformat() if envelope.published_at else None,
            ),
        )
        self.conn.commit()

    def list_events(self) -> List[EventEnvelope]:
        cursor = self.conn.execute("SELECT envelope FROM events ORDER BY published_at DESC")
        return [self._deserialize_envelope(row[0]) for row in cursor]

    def get_event(self, event_id: str) -> Optional[EventEnvelope]:
        row = self.conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        if row:
            return self._deserialize_envelope(row["envelope"])
        return None

    def has_event(self, event_id: str) -> bool:
        cursor = self.conn.execute("SELECT 1 FROM events WHERE id = ?", (event_id,))
        return cursor.fetchone() is not None

    def save_subscription(self, subscription: EventSubscription) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO subscriptions VALUES (?, ?, ?, ?, ?, ?)",
            (
                subscription.id,
                subscription.name,
                subscription.schema_id,
                subscription.subscriber,
                int(subscription.active),
                subscription.created_at.isoformat(),
            ),
        )
        self.conn.commit()

    def list_subscriptions(self) -> List[EventSubscription]:
        cursor = self.conn.execute("SELECT * FROM subscriptions ORDER BY created_at DESC")
        return [self._row_to_subscription(row) for row in cursor]

    def save_receipt(self, receipt: EventPublicationReceipt) -> None:
        self.conn.execute("DELETE FROM receipts WHERE event_id = ?", (receipt.event_id,))
        self.conn.execute(
            "INSERT INTO receipts VALUES (?, ?)",
            (receipt.event_id, self._canonical_dump(receipt.model_dump(by_alias=True, exclude_none=True))),
        )
        self.conn.commit()

    def get_receipt(self, event_id: str) -> Optional[EventPublicationReceipt]:
        row = self.conn.execute("SELECT * FROM receipts WHERE event_id = ?", (event_id,)).fetchone()
        if row:
            return EventPublicationReceipt.model_validate_json(row["content"])
        return None

    def save_replay(self, record: EventReplayRecord) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO replays VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                record.replay_id,
                record.event_id,
                record.requested_by,
                record.replayed_at.isoformat(),
                record.fingerprint,
                record.reason,
                self._canonical_dump(
                    [outcome.model_dump(by_alias=True, exclude_none=True) for outcome in record.delivery_outcomes]
                ),
            ),
        )
        self.conn.commit()

    def list_replays(self) -> List[EventReplayRecord]:
        cursor = self.conn.execute("SELECT * FROM replays ORDER BY replayed_at DESC")
        return [self._row_to_replay(row) for row in cursor]

    def get_replay(self, replay_id: str) -> Optional[EventReplayRecord]:
        row = self.conn.execute("SELECT * FROM replays WHERE replay_id = ?", (replay_id,)).fetchone()
        if row:
            return self._row_to_replay(row)
        return None

    def _serialize_envelope(self, envelope: EventEnvelope) -> str:
        payload = envelope.model_dump(by_alias=True, exclude_none=True)
        return json.dumps(payload, sort_keys=True, default=str)

    def _deserialize_envelope(self, raw: str) -> EventEnvelope:
        return EventEnvelope.model_validate_json(raw)

    def _row_to_schema(self, row: sqlite3.Row) -> EventSchema:
        return EventSchema(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            version=row["version"],
            definition=json.loads(row["definition"]),
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    def _row_to_subscription(self, row: sqlite3.Row) -> EventSubscription:
        return EventSubscription(
            id=row["id"],
            name=row["name"],
            schema_id=row["schema_id"],
            subscriber=row["subscriber"],
            active=bool(row["active"]),
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    def _row_to_replay(self, row: sqlite3.Row) -> EventReplayRecord:
        return EventReplayRecord(
            replay_id=row["replay_id"],
            event_id=row["event_id"],
            requested_by=row["requested_by"],
            replayed_at=datetime.fromisoformat(row["replayed_at"]),
            fingerprint=row["fingerprint"],
            reason=row["reason"],
            delivery_outcomes=[DeliveryOutcome.model_validate_json(outcome) for outcome in json.loads(row["outcomes"] or "[]")],
        )

    def _canonical_dump(self, data: Any) -> str:
        return json.dumps(data, sort_keys=True, default=str)
