import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import get_session

router = APIRouter(prefix="/api", tags=["images"])


class ImageCore(BaseModel):
    id: str
    sequence_id: str
    lng: float
    lat: float


class ImageReport(BaseModel):
    reason: str | None = None


class ImageDetail(ImageCore):
    altitude: float | None
    compass_angle: float | None
    width: int | None
    height: int | None
    thumb_url: str | None
    preview_url: str | None
    neighbors: list[str]


@router.get("/images", response_model=list[ImageCore])
def images_in_bbox(
    bbox: str = Query(..., description="min_lng,min_lat,max_lng,max_lat"),
    session: Session = Depends(get_session),
) -> list[ImageCore]:
    try:
        min_lng, min_lat, max_lng, max_lat = (float(v) for v in bbox.split(","))
    except ValueError as exc:
        raise HTTPException(
            status_code=400, detail="bbox must be 4 comma-separated floats"
        ) from exc
    rows = session.execute(
        text(
            """
            select id::text, sequence_id::text,
                   ST_X(geom::geometry) as lng, ST_Y(geom::geometry) as lat
            from images
            where ST_Intersects(geom, ST_MakeEnvelope(:a, :b, :c, :d, 4326)::geography)
            limit 5000
            """
        ),
        {"a": min_lng, "b": min_lat, "c": max_lng, "d": max_lat},
    ).all()
    return [ImageCore(id=r[0], sequence_id=r[1], lng=r.lng, lat=r.lat) for r in rows]


@router.get("/images/{image_id}", response_model=ImageDetail)
def image_detail(image_id: str, session: Session = Depends(get_session)) -> ImageDetail:
    try:
        iid = uuid.UUID(image_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="invalid image id") from exc
    row = session.execute(
        text(
            """
            select id::text, sequence_id::text,
                   ST_X(geom::geometry) as lng, ST_Y(geom::geometry) as lat,
                   altitude, heading, width, height, masked_path, preview_path
            from images where id = :id
            """
        ),
        {"id": iid},
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="image not found")
    neighbors = session.execute(
        text("select to_image_id::text from image_edges where from_image_id = :id"),
        {"id": iid},
    ).scalars().all()
    return ImageDetail(
        id=row[0], sequence_id=row[1], lng=row.lng, lat=row.lat,
        altitude=row.altitude, compass_angle=row.heading,
        width=row.width, height=row.height, thumb_url=row.masked_path,
        preview_url=row.preview_path,
        neighbors=list(neighbors),
    )


@router.post("/images/{image_id}/report", status_code=status.HTTP_202_ACCEPTED)
def report_image(
    image_id: str,
    report: ImageReport,
    session: Session = Depends(get_session),
) -> dict[str, str]:
    try:
        iid = uuid.UUID(image_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="invalid image id") from exc
    session.execute(
        text("insert into image_reports (image_id, reason) values (:id, :reason)"),
        {"id": iid, "reason": report.reason},
    )
    session.commit()
    return {"status": "received"}


@router.get("/sequences/{sequence_id}")
def sequence_detail(sequence_id: str, session: Session = Depends(get_session)) -> dict:
    try:
        sid = uuid.UUID(sequence_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="invalid sequence id") from exc
    image_ids = session.execute(
        text("select id::text from images where sequence_id = :sid order by seq_index"),
        {"sid": sid},
    ).scalars().all()
    return {"id": sequence_id, "image_ids": list(image_ids)}
