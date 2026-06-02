import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.engine import Row
from sqlalchemy.orm import Session


def insert_image(
    session: Session,
    *,
    sequence_id: uuid.UUID,
    seq_index: int,
    lon: float,
    lat: float,
    heading: float | None = None,
    altitude: float | None = None,
    captured_at: datetime | None = None,
    width: int | None = None,
    height: int | None = None,
) -> uuid.UUID:
    image_id = uuid.uuid4()
    session.execute(
        text(
            """
            insert into images (
                id, sequence_id, seq_index, geom, heading,
                altitude, captured_at, width, height
            )
            values (
                :id, :sequence_id, :seq_index,
                ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
                :heading, :altitude, :captured_at, :width, :height
            )
            """
        ),
        {
            "id": image_id,
            "sequence_id": sequence_id,
            "seq_index": seq_index,
            "lon": lon,
            "lat": lat,
            "heading": heading,
            "altitude": altitude,
            "captured_at": captured_at,
            "width": width,
            "height": height,
        },
    )
    return image_id


def images_in_bbox(
    session: Session,
    *,
    min_lon: float,
    min_lat: float,
    max_lon: float,
    max_lat: float,
) -> Sequence[Row]:
    return session.execute(
        text(
            """
            select id, seq_index, heading
            from images
            where ST_Intersects(
                geom,
                ST_MakeEnvelope(:min_lon, :min_lat, :max_lon, :max_lat, 4326)::geography
            )
            """
        ),
        {
            "min_lon": min_lon,
            "min_lat": min_lat,
            "max_lon": max_lon,
            "max_lat": max_lat,
        },
    ).all()
