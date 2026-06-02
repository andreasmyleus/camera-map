import uuid

import pytest
from sqlalchemy import text

from app.repositories.images import images_in_bbox, insert_image

pytestmark = pytest.mark.dbtest


def _make_capture_and_sequence(session):
    capture_id = uuid.uuid4()
    sequence_id = uuid.uuid4()
    session.execute(
        text("insert into captures (id, status) values (:id, 'done')"),
        {"id": capture_id},
    )
    session.execute(
        text("insert into sequences (id, capture_id) values (:sid, :cid)"),
        {"sid": sequence_id, "cid": capture_id},
    )
    return sequence_id


def test_insert_and_query_image_in_bbox(clean_db):
    session = clean_db
    sequence_id = _make_capture_and_sequence(session)

    image_id = insert_image(
        session,
        sequence_id=sequence_id,
        seq_index=0,
        lon=19.9468,
        lat=60.0973,
        heading=90.0,
    )

    inside = images_in_bbox(session, min_lon=19.9, min_lat=60.0, max_lon=20.0, max_lat=60.2)
    assert image_id in [row.id for row in inside]

    outside = images_in_bbox(session, min_lon=10.0, min_lat=50.0, max_lon=11.0, max_lat=51.0)
    assert image_id not in [row.id for row in outside]
