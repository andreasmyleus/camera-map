import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from arq.connections import RedisSettings

from app.config import settings
from app.pipeline.anonymize import BlurAnonymizer, NoOpAnonymizer
from app.pipeline.geo import bearing_deg
from app.pipeline.gpx import TrackPoint
from app.pipeline.sampling import select_by_distance
from app.storage import LocalStorage, ObjectStorage

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class FramePlan:
    timestamp_s: float
    lat: float
    lon: float
    heading: float | None
    altitude: float | None
    captured_at: datetime


def plan_frames(
    track: list[TrackPoint], *, video_start: datetime, spacing_m: float
) -> list[FramePlan]:
    indices = select_by_distance(track, spacing_m=spacing_m)
    plans: list[FramePlan] = []
    for idx in indices:
        point = track[idx]
        if idx + 1 < len(track):
            nxt = track[idx + 1]
            heading = bearing_deg(point.lat, point.lon, nxt.lat, nxt.lon)
        else:
            heading = plans[-1].heading if plans else None
        plans.append(
            FramePlan(
                timestamp_s=(point.time - video_start).total_seconds(),
                lat=point.lat,
                lon=point.lon,
                heading=heading,
                altitude=point.ele,
                captured_at=point.time,
            )
        )
    return plans


def _download_raw(storage: ObjectStorage, capture_id: str, kind: str) -> str:
    """Download a stored object (video|gpx) to a temp file and return its path."""
    import tempfile

    from app.db import SessionLocal

    if kind == "gpx":
        key = f"captures/{capture_id}/track.gpx"
        suffix = ".gpx"
    else:
        import uuid

        from sqlalchemy import text

        session = SessionLocal()
        try:
            row = session.execute(
                text("select raw_object_path from captures where id = :id"),
                {"id": uuid.UUID(capture_id)},
            ).first()
        finally:
            session.close()
        key = row.raw_object_path
        suffix = Path(key).suffix or ".bin"

    data = storage.get(key)
    fd, path = tempfile.mkstemp(suffix=suffix)
    with open(fd, "wb") as fh:
        fh.write(data)
    return path


def _build_preview(masked: bytes, *, max_width: int = 2048) -> bytes:
    """Downscale a masked JPEG to a preview no wider than max_width.

    Returns the original bytes unchanged when the image is already narrow enough.
    """
    import io

    from PIL import Image

    with Image.open(io.BytesIO(masked)) as img:
        if img.width <= max_width:
            return masked
        height = round(img.height * max_width / img.width)
        preview = img.resize((max_width, height), Image.LANCZOS)
        if preview.mode != "RGB":
            preview = preview.convert("RGB")
        buf = io.BytesIO()
        preview.save(buf, format="JPEG", quality=85)
        return buf.getvalue()


async def on_startup(ctx: dict) -> None:
    # LocalStorage for now; swap for SupabaseStorage in production.
    storage = LocalStorage(
        base_dir=Path(settings.storage_base_dir), base_url=settings.media_base_url
    )
    ctx["storage"] = storage

    if settings.anonymizer_weights:
        from app.pipeline.detector_yolo import YoloDetector

        ctx["anonymizer"] = BlurAnonymizer(YoloDetector(settings.anonymizer_weights))
    else:
        logger.warning(
            "Anonymization is DISABLED (no anonymizer_weights configured). "
            "Production MUST set anonymizer_weights to comply with GDPR."
        )
        ctx["anonymizer"] = NoOpAnonymizer()

    ctx["resolve_video"] = lambda cid: _download_raw(ctx["storage"], cid, "video")
    ctx["resolve_gpx"] = lambda cid: _download_raw(ctx["storage"], cid, "gpx")
    ctx["spacing_m"] = settings.frame_spacing_m


async def process_capture(ctx: dict, capture_id: str) -> None:
    import tempfile
    import uuid

    from sqlalchemy import text

    from app.db import SessionLocal
    from app.pipeline.frames import extract_frame_at
    from app.pipeline.geo import bearing_deg, haversine_m
    from app.pipeline.gpx import parse_gpx
    from app.pipeline.graph import ImagePoint, sequence_edges, spatial_edges
    from app.repositories.captures import set_status
    from app.repositories.edges import find_nearby_other_sequence_images, insert_edge
    from app.repositories.images import insert_image
    from app.repositories.sequences import create_sequence

    anonymizer = ctx["anonymizer"]
    storage = ctx["storage"]
    video_path = ctx["resolve_video"](capture_id)
    gpx_path = ctx["resolve_gpx"](capture_id)

    track = parse_gpx(gpx_path)
    # MVP convention: assume video and GPS started together, so the video
    # start equals the first track timestamp. Mis-synced clocks will mis-place
    # frames along the track.
    video_start = track[0].time
    plans = plan_frames(track, video_start=video_start, spacing_m=ctx.get("spacing_m", 3.0))

    threshold_m = 15.0
    session = SessionLocal()
    try:
        set_status(session, uuid.UUID(capture_id), "processing")
        sequence_id = create_sequence(session, capture_id=uuid.UUID(capture_id))
        points: list[ImagePoint] = []
        with tempfile.TemporaryDirectory() as tmp:
            for i, plan in enumerate(plans):
                local = f"{tmp}/{i}.jpg"
                extract_frame_at(video_path, plan.timestamp_s, local)
                with open(local, "rb") as fh:
                    masked = anonymizer.anonymize(fh.read())
                from PIL import Image

                with Image.open(local) as img:
                    width, height = img.size
                # One directory per image. The full-resolution masked image and a
                # downscaled preview live side by side. A tiled full-resolution
                # pyramid could be added under this same prefix as a future
                # enhancement (needs MapillaryJS tiled-image plumbing).
                prefix = f"captures/{capture_id}/{i}/"
                full_url = storage.put(
                    f"{prefix}full.jpg", masked, content_type="image/jpeg"
                )
                preview = _build_preview(masked)
                preview_url = storage.put(
                    f"{prefix}preview.jpg", preview, content_type="image/jpeg"
                )
                image_id = insert_image(
                    session, sequence_id=sequence_id, seq_index=i,
                    lon=plan.lon, lat=plan.lat, heading=plan.heading,
                    altitude=plan.altitude, captured_at=plan.captured_at,
                    width=width, height=height,
                    preview_path=preview_url, tiles_prefix=prefix,
                )
                session.execute(
                    text(
                        "update images set masked_path = :p, is_masked = true where id = :id"
                    ),
                    {"p": full_url, "id": image_id},
                )
                # Cross-drive spatial edges: connect to nearby images from other
                # sequences (intersections between different drives).
                for other_id in find_nearby_other_sequence_images(
                    session, lat=plan.lat, lon=plan.lon, sequence_id=sequence_id,
                    threshold_m=threshold_m, exclude_image_id=image_id,
                ):
                    orow = session.execute(
                        text(
                            "select ST_Y(geom::geometry) as lat, ST_X(geom::geometry) as lon "
                            "from images where id = :id"
                        ),
                        {"id": other_id},
                    ).first()
                    dist = haversine_m(plan.lat, plan.lon, orow.lat, orow.lon)
                    fwd = bearing_deg(plan.lat, plan.lon, orow.lat, orow.lon)
                    rev = bearing_deg(orow.lat, orow.lon, plan.lat, plan.lon)
                    insert_edge(
                        session, from_image_id=image_id, to_image_id=other_id, kind="spatial",
                        distance_m=dist, bearing=fwd,
                    )
                    insert_edge(
                        session, from_image_id=other_id, to_image_id=image_id, kind="spatial",
                        distance_m=dist, bearing=rev,
                    )
                points.append(ImagePoint(str(image_id), str(sequence_id), i, plan.lat, plan.lon))
        for edge in sequence_edges(points) + spatial_edges(points, threshold_m=threshold_m):
            insert_edge(
                session, from_image_id=uuid.UUID(edge.from_id), to_image_id=uuid.UUID(edge.to_id),
                kind=edge.kind, distance_m=edge.distance_m, bearing=edge.bearing,
            )
        set_status(session, uuid.UUID(capture_id), "done")
        session.commit()
    except Exception:
        session.rollback()
        set_status(session, uuid.UUID(capture_id), "failed")
        session.commit()
        raise
    finally:
        session.close()


class WorkerSettings:
    functions = [process_capture]
    on_startup = on_startup
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
