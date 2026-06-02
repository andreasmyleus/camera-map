import uuid
from pathlib import Path

from arq import create_pool
from arq.connections import RedisSettings
from fastapi import APIRouter, Depends, Form, UploadFile, status
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_session
from app.repositories.captures import create_capture
from app.storage import get_storage

router = APIRouter(prefix="/captures", tags=["captures"])


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def upload_capture(
    video: UploadFile,
    gpx: UploadFile,
    camera: str | None = Form(None),
    session: Session = Depends(get_session),
) -> dict[str, str]:
    capture_id = uuid.uuid4()
    ext = Path(video.filename or "").suffix or ".mp4"
    raw_key = f"captures/{capture_id}/raw{ext}"
    gpx_key = f"captures/{capture_id}/track.gpx"

    storage = get_storage()
    storage.put(
        raw_key,
        await video.read(),
        content_type=video.content_type or "application/octet-stream",
    )
    storage.put(
        gpx_key,
        await gpx.read(),
        content_type=gpx.content_type or "application/gpx+xml",
    )

    create_capture(
        session, camera=camera, raw_object_path=raw_key, capture_id=capture_id
    )
    session.commit()

    pool = await create_pool(RedisSettings.from_dsn(settings.redis_url))
    await pool.enqueue_job("process_capture", str(capture_id))

    return {"capture_id": str(capture_id), "status": "queued"}
