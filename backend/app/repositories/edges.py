import uuid

from sqlalchemy import text
from sqlalchemy.orm import Session


def find_nearby_other_sequence_images(
    session: Session,
    *,
    lat: float,
    lon: float,
    sequence_id: uuid.UUID,
    threshold_m: float,
    exclude_image_id: uuid.UUID,
) -> list[uuid.UUID]:
    """Image ids from other sequences within threshold_m, for cross-drive spatial edges."""
    rows = session.execute(
        text(
            """
            select id
            from images
            where sequence_id <> :sequence_id
              and id <> :exclude
              and ST_DWithin(
                  geom,
                  ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)::geography,
                  :threshold
              )
            """
        ),
        {
            "sequence_id": sequence_id,
            "exclude": exclude_image_id,
            "lon": lon,
            "lat": lat,
            "threshold": threshold_m,
        },
    ).all()
    return [row.id for row in rows]


def insert_edge(
    session: Session,
    *,
    from_image_id: uuid.UUID,
    to_image_id: uuid.UUID,
    kind: str,
    distance_m: float,
    bearing: float,
) -> None:
    session.execute(
        text(
            "insert into image_edges (from_image_id, to_image_id, kind, distance_m, bearing) "
            "values (:f, :t, :kind, :dist, :bearing) on conflict do nothing"
        ),
        {
            "f": from_image_id,
            "t": to_image_id,
            "kind": kind,
            "dist": distance_m,
            "bearing": bearing,
        },
    )
