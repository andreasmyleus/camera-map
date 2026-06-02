import uuid

from sqlalchemy import text
from sqlalchemy.orm import Session


def create_capture(
    session: Session,
    *,
    camera: str | None,
    raw_object_path: str,
    capture_id: uuid.UUID | None = None,
) -> uuid.UUID:
    if capture_id is None:
        capture_id = uuid.uuid4()
    session.execute(
        text(
            "insert into captures (id, camera, raw_object_path, status) "
            "values (:id, :camera, :path, 'uploaded')"
        ),
        {"id": capture_id, "camera": camera, "path": raw_object_path},
    )
    return capture_id


def set_status(session: Session, capture_id: uuid.UUID, status: str) -> None:
    session.execute(
        text("update captures set status = :status where id = :id"),
        {"status": status, "id": capture_id},
    )
