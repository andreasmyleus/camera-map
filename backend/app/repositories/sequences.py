import uuid

from sqlalchemy import text
from sqlalchemy.orm import Session


def create_sequence(
    session: Session, *, capture_id: uuid.UUID, name: str | None = None
) -> uuid.UUID:
    sequence_id = uuid.uuid4()
    session.execute(
        text("insert into sequences (id, capture_id, name) values (:id, :cid, :name)"),
        {"id": sequence_id, "cid": capture_id, "name": name},
    )
    return sequence_id
