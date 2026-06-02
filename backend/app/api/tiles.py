from fastapi import APIRouter, Depends, Response
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import get_session

router = APIRouter(prefix="/tiles", tags=["tiles"])

# Builds a Mapbox Vector Tile with two layers: image points and sequence lines,
# clipped to the requested z/x/y tile envelope.
_MVT_SQL = text(
    """
    with bounds as (
        select ST_TileEnvelope(:z, :x, :y) as geom
    ),
    img as (
        select ST_AsMVTGeom(ST_Transform(i.geom::geometry, 3857), b.geom) as geom,
               i.id::text as id, i.sequence_id::text as sequence_id, i.heading
        from images i, bounds b
        where ST_Intersects(ST_Transform(i.geom::geometry, 3857), b.geom)
    ),
    seq as (
        select ST_AsMVTGeom(
                   ST_Transform(ST_MakeLine(i.geom::geometry order by i.seq_index), 3857),
                   b.geom
               ) as geom,
               i.sequence_id::text as sequence_id
        from images i, bounds b
        where i.sequence_id in (
            select distinct i2.sequence_id
            from images i2
            where ST_Intersects(ST_Transform(i2.geom::geometry, 3857), b.geom)
        )
        group by i.sequence_id, b.geom
    )
    select
        (select ST_AsMVT(img.*, 'images') from img) ||
        (select ST_AsMVT(seq.*, 'sequences') from seq) as tile
    """
)


@router.get("/{z}/{x}/{y}.mvt")
def get_tile(z: int, x: int, y: int, session: Session = Depends(get_session)) -> Response:
    row = session.execute(_MVT_SQL, {"z": z, "x": x, "y": y}).first()
    tile = row.tile if row and row.tile is not None else b""
    return Response(content=bytes(tile), media_type="application/vnd.mapbox-vector-tile")
