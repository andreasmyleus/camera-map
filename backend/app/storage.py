from pathlib import Path
from typing import Protocol


class ObjectStorage(Protocol):
    def put(self, key: str, data: bytes, *, content_type: str) -> str: ...
    def get(self, key: str) -> bytes: ...
    def url(self, key: str) -> str: ...


class LocalStorage:
    def __init__(self, *, base_dir: Path, base_url: str) -> None:
        self._base_dir = Path(base_dir)
        self._base_url = base_url.rstrip("/")

    def put(self, key: str, data: bytes, *, content_type: str) -> str:
        path = self._base_dir / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return self.url(key)

    def get(self, key: str) -> bytes:
        return (self._base_dir / key).read_bytes()

    def url(self, key: str) -> str:
        return f"{self._base_url}/{key}"


class SupabaseStorage:
    """Production storage backed by a Supabase Storage bucket."""

    def __init__(self, *, client, bucket: str, public_base_url: str) -> None:
        self._client = client
        self._bucket = bucket
        self._base = public_base_url.rstrip("/")

    def put(self, key: str, data: bytes, *, content_type: str) -> str:
        self._client.storage.from_(self._bucket).upload(
            key, data, {"content-type": content_type, "upsert": "true"}
        )
        return self.url(key)

    def get(self, key: str) -> bytes:
        return self._client.storage.from_(self._bucket).download(key)

    def url(self, key: str) -> str:
        return f"{self._base}/{key}"


def get_storage() -> ObjectStorage:
    """Build the default object storage from settings (LocalStorage for now)."""
    from app.config import settings

    return LocalStorage(
        base_dir=Path(settings.storage_base_dir), base_url=settings.media_base_url
    )
