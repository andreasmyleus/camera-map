
import pytest
from sqlalchemy import text

from app.repositories.captures import create_capture, set_status
from app.repositories.edges import insert_edge
from app.repositories.images import insert_image
from app.repositories.sequences import create_sequence

pytestmark = pytest.mark.dbtest


def test_full_write_chain(clean_db):
    session = clean_db
    capture_id = create_capture(session, camera="Insta360 X4", raw_object_path="captures/x/raw.mp4")
    sequence_id = create_sequence(session, capture_id=capture_id)
    a = insert_image(
        session, sequence_id=sequence_id, seq_index=0, lon=19.9, lat=60.0, heading=0.0
    )
    b = insert_image(
        session, sequence_id=sequence_id, seq_index=1, lon=19.9, lat=60.001, heading=0.0
    )
    insert_edge(
        session, from_image_id=a, to_image_id=b, kind="sequence", distance_m=111.0, bearing=0.0
    )
    set_status(session, capture_id, "done")

    count = session.execute(text("select count(*) from image_edges")).scalar()
    assert count == 1
