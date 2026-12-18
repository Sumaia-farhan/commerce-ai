from datetime import UTC, datetime

from pymongo.database import Database


def record(db: Database, actor_id, entity_type: str, entity_id, action: str, change_summary: dict) -> None:
    db.audit_logs.insert_one({
        "actorId": actor_id, "entityType": entity_type, "entityId": entity_id,
        "action": action, "changeSummary": change_summary, "createdAt": datetime.now(UTC),
    })
