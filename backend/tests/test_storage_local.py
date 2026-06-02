from pathlib import Path

from app.storage import LocalStorage


def test_local_storage_put_and_read(tmp_path: Path):
    storage = LocalStorage(base_dir=tmp_path, base_url="http://localhost:8000/media")
    url = storage.put("captures/x/0.jpg", b"hello", content_type="image/jpeg")
    assert url == "http://localhost:8000/media/captures/x/0.jpg"
    assert (tmp_path / "captures" / "x" / "0.jpg").read_bytes() == b"hello"


def test_local_storage_get(tmp_path: Path):
    storage = LocalStorage(base_dir=tmp_path, base_url="http://localhost:8000/media")
    storage.put("captures/x/0.jpg", b"hello", content_type="image/jpeg")
    assert storage.get("captures/x/0.jpg") == b"hello"
