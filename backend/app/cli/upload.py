import argparse
import asyncio
import uuid
from pathlib import Path

from arq import create_pool
from arq.connections import RedisSettings

from app.config import settings
from app.db import SessionLocal
from app.repositories.captures import create_capture


async def _main(video: str, gpx: str, camera: str | None) -> None:
    capture_id = uuid.uuid4()
    raw_path = f"captures/{capture_id}/raw{Path(video).suffix}"
    session = SessionLocal()
    try:
        create_capture(session, camera=camera, raw_object_path=raw_path)
        session.commit()
    finally:
        session.close()
    pool = await create_pool(RedisSettings.from_dsn(settings.redis_url))
    await pool.enqueue_job("process_capture", str(capture_id))
    print(f"queued capture {capture_id}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload a 360 capture and enqueue processing")
    parser.add_argument("--video", required=True)
    parser.add_argument("--gpx", required=True)
    parser.add_argument("--camera", default=None)
    args = parser.parse_args()
    asyncio.run(_main(args.video, args.gpx, args.camera))


if __name__ == "__main__":
    main()
