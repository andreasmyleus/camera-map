from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles


def mount_dev_media(app: FastAPI, *, base_dir: str = "media") -> None:
    """Serve locally stored images in dev. In production, Supabase Storage serves them directly."""
    path = Path(base_dir)
    path.mkdir(parents=True, exist_ok=True)
    app.mount("/media", StaticFiles(directory=str(path)), name="media")
