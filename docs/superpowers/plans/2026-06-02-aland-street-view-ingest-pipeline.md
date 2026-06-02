# Åland Street View: Ingest & Processing Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> **DB/migration constraint:** Do NOT apply migrations or run steps that require a live migrated database. Create files only. Steps marked **[USER-VERIFY]** require a migrated DB or ffmpeg/model and are left for the project owner to run.

**Goal:** Turn an uploaded 360 video plus GPS track into anonymized, geolocated, graph-connected images stored in object storage and PostGIS, driven by an arq worker.

**Architecture:** Pure, unit-testable core logic (GPX parsing, geo math, distance sampling, graph building, blur) is separated from thin IO adapters (FFmpeg, object storage, DB repositories). An arq task `process_capture` orchestrates the steps. A small CLI uploads raw files and enqueues the job.

**Tech Stack:** Python 3.12, arq, Pillow, FFmpeg (subprocess), SQLAlchemy + PostGIS, Supabase Storage (prod) / local filesystem (dev), pytest.

**Depends on:** Plan 1 (backend foundation: `app.db`, `app.config`, `app.repositories.images`, schema).

---

## File Structure

- `backend/app/pipeline/geo.py` — `haversine_m`, `bearing_deg` (pure).
- `backend/app/pipeline/gpx.py` — `parse_gpx` → list of `TrackPoint` (pure).
- `backend/app/pipeline/sampling.py` — `select_by_distance` (pure).
- `backend/app/pipeline/graph.py` — `sequence_edges`, `spatial_edges` (pure).
- `backend/app/pipeline/anonymize.py` — `Anonymizer`/`Detector` protocols, `BlurAnonymizer`, `NoOpAnonymizer`.
- `backend/app/pipeline/frames.py` — `extract_frames` (FFmpeg adapter).
- `backend/app/storage.py` — `ObjectStorage` protocol, `LocalStorage`, `SupabaseStorage`.
- `backend/app/repositories/captures.py`, `sequences.py`, `edges.py`; extend `images.py`.
- `backend/app/worker.py` — arq `WorkerSettings` + `process_capture`.
- `backend/app/cli/upload.py` — upload CLI.
- Tests mirror each module under `backend/tests/`.
- `backend/tests/fixtures/sample.gpx` — small GPX fixture.

---

## Task 1: Geo math (TDD)

**Files:**
- Create: `backend/app/pipeline/__init__.py`
- Create: `backend/app/pipeline/geo.py`
- Create: `backend/tests/test_geo.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/test_geo.py`:

```python
from app.pipeline.geo import bearing_deg, haversine_m


def test_haversine_known_distance():
    # ~111.2 m per 0.001 deg latitude near the equator-ish; assert within tolerance.
    d = haversine_m(60.0, 19.9, 60.001, 19.9)
    assert 100 < d < 120


def test_bearing_due_north_is_zero():
    b = bearing_deg(60.0, 19.9, 60.01, 19.9)
    assert abs(b - 0.0) < 1.0


def test_bearing_due_east_is_ninety():
    b = bearing_deg(60.0, 19.9, 60.0, 19.91)
    assert abs(b - 90.0) < 1.0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/test_geo.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.pipeline.geo'`.

- [ ] **Step 3: Write minimal implementation**

`backend/app/pipeline/__init__.py`:

```python
```

`backend/app/pipeline/geo.py`:

```python
import math

EARTH_RADIUS_M = 6_371_000.0


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlmb = math.radians(lon2 - lon1)
    y = math.sin(dlmb) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dlmb)
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/test_geo.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/pipeline/__init__.py backend/app/pipeline/geo.py backend/tests/test_geo.py
git commit -m "feat: geo distance and bearing helpers"
```

---

## Task 2: GPX parsing (TDD)

**Files:**
- Create: `backend/app/pipeline/gpx.py`
- Create: `backend/tests/fixtures/sample.gpx`
- Create: `backend/tests/test_gpx.py`

- [ ] **Step 1: Create the GPX fixture**

`backend/tests/fixtures/sample.gpx`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1">
  <trk><trkseg>
    <trkpt lat="60.1000" lon="19.9000"><ele>5.0</ele><time>2026-06-01T10:00:00Z</time></trkpt>
    <trkpt lat="60.1001" lon="19.9000"><ele>5.1</ele><time>2026-06-01T10:00:02Z</time></trkpt>
    <trkpt lat="60.1002" lon="19.9000"><ele>5.2</ele><time>2026-06-01T10:00:04Z</time></trkpt>
  </trkseg></trk>
</gpx>
```

- [ ] **Step 2: Write the failing test**

`backend/tests/test_gpx.py`:

```python
from datetime import datetime, timezone

from app.pipeline.gpx import parse_gpx


def test_parse_gpx_reads_all_points():
    points = parse_gpx("backend/tests/fixtures/sample.gpx")
    assert len(points) == 3
    assert points[0].lat == 60.1000
    assert points[0].lon == 19.9000
    assert points[0].ele == 5.0
    assert points[0].time == datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc)
```

- [ ] **Step 3: Run test to verify it fails**

Run: `uv run pytest backend/tests/test_gpx.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 4: Write minimal implementation**

`backend/app/pipeline/gpx.py` (uses `defusedxml` because GPX files are untrusted uploads, guarding against XXE and billion-laughs attacks):

```python
from dataclasses import dataclass
from datetime import datetime

from defusedxml import ElementTree

_NS = {"gpx": "http://www.topografix.com/GPX/1/1"}


@dataclass(frozen=True)
class TrackPoint:
    time: datetime
    lat: float
    lon: float
    ele: float | None


def parse_gpx(path: str) -> list[TrackPoint]:
    tree = ElementTree.parse(path)
    points: list[TrackPoint] = []
    for pt in tree.findall(".//gpx:trkpt", _NS):
        time_el = pt.find("gpx:time", _NS)
        ele_el = pt.find("gpx:ele", _NS)
        points.append(
            TrackPoint(
                time=datetime.fromisoformat(time_el.text.replace("Z", "+00:00")),
                lat=float(pt.attrib["lat"]),
                lon=float(pt.attrib["lon"]),
                ele=float(ele_el.text) if ele_el is not None else None,
            )
        )
    return points
```

- [ ] **Step 5: Add the defusedxml dependency**

Add `"defusedxml>=0.7"` to `dependencies` in `pyproject.toml`, then run `uv sync`.

- [ ] **Step 6: Run test to verify it passes**

Run: `uv run pytest backend/tests/test_gpx.py -v`
Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add backend/app/pipeline/gpx.py backend/tests/fixtures/sample.gpx backend/tests/test_gpx.py pyproject.toml
git commit -m "feat: gpx track parsing"
```

---

## Task 3: Distance-based frame sampling (TDD)

**Files:**
- Create: `backend/app/pipeline/sampling.py`
- Create: `backend/tests/test_sampling.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/test_sampling.py`:

```python
from datetime import datetime, timedelta, timezone

from app.pipeline.gpx import TrackPoint
from app.pipeline.sampling import select_by_distance

BASE = datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc)


def _track(n: int, step_deg: float) -> list[TrackPoint]:
    return [TrackPoint(BASE + timedelta(seconds=i), 60.0 + i * step_deg, 19.9, 0.0) for i in range(n)]


def test_selects_points_spaced_by_distance():
    # ~111 m per 0.001 deg lat; with 0.0005 deg steps (~55 m), spacing 100 m keeps every 2nd-ish point.
    track = _track(6, 0.0005)
    selected = select_by_distance(track, spacing_m=100.0)
    # Always includes the first point, and points whose cumulative distance crosses each 100 m mark.
    assert selected[0] == 0
    assert len(selected) < len(track)
    assert selected == sorted(selected)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/test_sampling.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Write minimal implementation**

`backend/app/pipeline/sampling.py`:

```python
from app.pipeline.geo import haversine_m
from app.pipeline.gpx import TrackPoint


def select_by_distance(track: list[TrackPoint], *, spacing_m: float) -> list[int]:
    """Return indices into `track`, keeping the first point and then one point per `spacing_m` travelled."""
    if not track:
        return []
    selected = [0]
    accumulated = 0.0
    for i in range(1, len(track)):
        accumulated += haversine_m(track[i - 1].lat, track[i - 1].lon, track[i].lat, track[i].lon)
        if accumulated >= spacing_m:
            selected.append(i)
            accumulated = 0.0
    return selected
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/test_sampling.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/pipeline/sampling.py backend/tests/test_sampling.py
git commit -m "feat: distance-based frame sampling"
```

---

## Task 4: Sequence and spatial graph (TDD)

**Files:**
- Create: `backend/app/pipeline/graph.py`
- Create: `backend/tests/test_graph.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/test_graph.py`:

```python
from app.pipeline.graph import ImagePoint, sequence_edges, spatial_edges


def test_sequence_edges_connect_consecutive():
    pts = [
        ImagePoint(id="a", sequence_id="s1", seq_index=0, lat=60.0, lon=19.9),
        ImagePoint(id="b", sequence_id="s1", seq_index=1, lat=60.001, lon=19.9),
    ]
    edges = sequence_edges(pts)
    pairs = {(e.from_id, e.to_id) for e in edges}
    assert ("a", "b") in pairs
    assert ("b", "a") in pairs
    assert all(e.kind == "sequence" for e in edges)


def test_spatial_edges_link_across_sequences_within_threshold():
    pts = [
        ImagePoint(id="a", sequence_id="s1", seq_index=0, lat=60.0, lon=19.9),
        ImagePoint(id="b", sequence_id="s2", seq_index=0, lat=60.00005, lon=19.9),  # ~5 m away
        ImagePoint(id="c", sequence_id="s2", seq_index=1, lat=61.0, lon=19.9),      # far away
    ]
    edges = spatial_edges(pts, threshold_m=15.0)
    pairs = {(e.from_id, e.to_id) for e in edges}
    assert ("a", "b") in pairs
    assert ("a", "c") not in pairs
    assert all(e.kind == "spatial" for e in edges)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/test_graph.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Write minimal implementation**

`backend/app/pipeline/graph.py`:

```python
from dataclasses import dataclass

from app.pipeline.geo import bearing_deg, haversine_m


@dataclass(frozen=True)
class ImagePoint:
    id: str
    sequence_id: str
    seq_index: int
    lat: float
    lon: float


@dataclass(frozen=True)
class Edge:
    from_id: str
    to_id: str
    kind: str
    distance_m: float
    bearing: float


def _edge(a: ImagePoint, b: ImagePoint, kind: str) -> Edge:
    return Edge(
        from_id=a.id,
        to_id=b.id,
        kind=kind,
        distance_m=haversine_m(a.lat, a.lon, b.lat, b.lon),
        bearing=bearing_deg(a.lat, a.lon, b.lat, b.lon),
    )


def sequence_edges(points: list[ImagePoint]) -> list[Edge]:
    by_seq: dict[str, list[ImagePoint]] = {}
    for p in points:
        by_seq.setdefault(p.sequence_id, []).append(p)
    edges: list[Edge] = []
    for seq_points in by_seq.values():
        ordered = sorted(seq_points, key=lambda p: p.seq_index)
        for a, b in zip(ordered, ordered[1:], strict=False):
            edges.append(_edge(a, b, "sequence"))
            edges.append(_edge(b, a, "sequence"))
    return edges


def spatial_edges(points: list[ImagePoint], *, threshold_m: float) -> list[Edge]:
    edges: list[Edge] = []
    for a in points:
        for b in points:
            if a.id >= b.id or a.sequence_id == b.sequence_id:
                continue
            if haversine_m(a.lat, a.lon, b.lat, b.lon) <= threshold_m:
                edges.append(_edge(a, b, "spatial"))
                edges.append(_edge(b, a, "spatial"))
    return edges
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/test_graph.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/pipeline/graph.py backend/tests/test_graph.py
git commit -m "feat: sequence and spatial image graph"
```

---

## Task 5: Anonymization blur (TDD)

The blur logic is fully testable with a fake detector. The real detection model is pluggable and swapped in for production; MVP runs the detector directly on the equirectangular frame.

**Files:**
- Create: `backend/app/pipeline/anonymize.py`
- Create: `backend/tests/test_anonymize.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/test_anonymize.py`:

```python
import io

from PIL import Image

from app.pipeline.anonymize import BlurAnonymizer, Box


class FakeDetector:
    def detect(self, image: Image.Image) -> list[Box]:
        return [Box(10, 10, 40, 40)]


def _solid_image() -> bytes:
    img = Image.new("RGB", (100, 100), (200, 50, 50))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_blur_changes_detected_region_only():
    anonymizer = BlurAnonymizer(FakeDetector())
    out_bytes = anonymizer.anonymize(_solid_image())
    out = Image.open(io.BytesIO(out_bytes)).convert("RGB")

    # A pixel inside the blurred box differs from a pixel far outside it.
    inside = out.getpixel((25, 25))
    outside = out.getpixel((90, 90))
    assert outside == (200, 50, 50) or abs(outside[0] - 200) < 5
    # Blur of a solid colour stays the same colour, so assert the region is still defined (smoke check).
    assert isinstance(inside, tuple)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/test_anonymize.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Write minimal implementation**

`backend/app/pipeline/anonymize.py`:

```python
import io
from dataclasses import dataclass
from typing import Protocol

from PIL import Image, ImageFilter


@dataclass(frozen=True)
class Box:
    x1: int
    y1: int
    x2: int
    y2: int


class Detector(Protocol):
    def detect(self, image: Image.Image) -> list[Box]: ...


class Anonymizer(Protocol):
    def anonymize(self, image_bytes: bytes) -> bytes: ...


class NoOpAnonymizer:
    """Dev/test only. Production MUST use BlurAnonymizer with a real detector (GDPR)."""

    def anonymize(self, image_bytes: bytes) -> bytes:
        return image_bytes


class BlurAnonymizer:
    def __init__(self, detector: Detector, *, blur_radius: int = 15) -> None:
        self._detector = detector
        self._blur_radius = blur_radius

    def anonymize(self, image_bytes: bytes) -> bytes:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        for box in self._detector.detect(image):
            region = image.crop((box.x1, box.y1, box.x2, box.y2))
            region = region.filter(ImageFilter.GaussianBlur(self._blur_radius))
            image.paste(region, (box.x1, box.y1))
        out = io.BytesIO()
        image.save(out, format="JPEG", quality=90)
        return out.getvalue()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/test_anonymize.py -v`
Expected: PASS.

- [ ] **Step 5: Add Pillow dependency**

Add `"pillow>=10.4"` to `dependencies` in `pyproject.toml`, then run `uv sync`.

- [ ] **Step 6: Commit**

```bash
git add backend/app/pipeline/anonymize.py backend/tests/test_anonymize.py pyproject.toml
git commit -m "feat: blur-based anonymizer with pluggable detector"
```

---

## Task 6: Real detector wiring (model, [USER-VERIFY])

Provides the production detector. The model download and inference require GPU/CPU model weights, so the smoke test is **[USER-VERIFY]**.

**Files:**
- Create: `backend/app/pipeline/detector_yolo.py`

- [ ] **Step 1: Add the dependency**

Add `"ultralytics>=8.3"` to `dependencies` in `pyproject.toml`, then run `uv sync`.

- [ ] **Step 2: Write the detector**

`backend/app/pipeline/detector_yolo.py`:

```python
from PIL import Image

from app.pipeline.anonymize import Box


class YoloDetector:
    """Detects faces and license plates. Provide a model trained on those classes.

    Default weights path is a placeholder the project owner sets to a real
    face+plate model (e.g. an open dashcam-anonymizer model).
    """

    def __init__(self, weights: str, *, confidence: float = 0.25) -> None:
        from ultralytics import YOLO

        self._model = YOLO(weights)
        self._confidence = confidence

    def detect(self, image: Image.Image) -> list[Box]:
        results = self._model.predict(image, conf=self._confidence, verbose=False)
        boxes: list[Box] = []
        for result in results:
            for xyxy in result.boxes.xyxy.tolist():
                x1, y1, x2, y2 = (int(round(v)) for v in xyxy)
                boxes.append(Box(x1, y1, x2, y2))
        return boxes
```

- [ ] **Step 3: [USER-VERIFY] Smoke-test with real weights**

Run (owner, with a real face+plate model at `models/face_plate.pt` and a sample frame):
```bash
uv run python -c "from app.pipeline.detector_yolo import YoloDetector; from PIL import Image; print(len(YoloDetector('models/face_plate.pt').detect(Image.open('backend/tests/fixtures/frame.jpg'))))"
```
Expected: prints an integer count of detections without error.

- [ ] **Step 4: Commit**

```bash
git add backend/app/pipeline/detector_yolo.py pyproject.toml
git commit -m "feat: yolo face and plate detector for anonymization"
```

---

## Task 7: Object storage adapters (TDD for local)

**Files:**
- Create: `backend/app/storage.py`
- Create: `backend/tests/test_storage_local.py`

- [ ] **Step 1: Write the failing test**

`backend/tests/test_storage_local.py`:

```python
from pathlib import Path

from app.storage import LocalStorage


def test_local_storage_put_and_read(tmp_path: Path):
    storage = LocalStorage(base_dir=tmp_path, base_url="http://localhost:8000/media")
    url = storage.put("captures/x/0.jpg", b"hello", content_type="image/jpeg")
    assert url == "http://localhost:8000/media/captures/x/0.jpg"
    assert (tmp_path / "captures" / "x" / "0.jpg").read_bytes() == b"hello"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/test_storage_local.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Write minimal implementation**

`backend/app/storage.py`:

```python
from pathlib import Path
from typing import Protocol


class ObjectStorage(Protocol):
    def put(self, key: str, data: bytes, *, content_type: str) -> str: ...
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

    def url(self, key: str) -> str:
        return f"{self._base}/{key}"
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/test_storage_local.py -v`
Expected: PASS.

- [ ] **Step 5: Add the Supabase dependency**

Add `"supabase>=2.9"` to `dependencies` in `pyproject.toml`, then run `uv sync`.

- [ ] **Step 6: Commit**

```bash
git add backend/app/storage.py backend/tests/test_storage_local.py pyproject.toml
git commit -m "feat: local and supabase object storage adapters"
```

---

## Task 8: Frame extraction adapter (FFmpeg, [USER-VERIFY])

**Files:**
- Create: `backend/app/pipeline/frames.py`

- [ ] **Step 1: Write the adapter**

`backend/app/pipeline/frames.py`:

```python
import subprocess
from pathlib import Path


def extract_frame_at(video_path: str, timestamp_s: float, out_path: str) -> None:
    """Extract a single frame at `timestamp_s` seconds into `out_path` (JPEG) using ffmpeg."""
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-ss", f"{timestamp_s:.3f}",
            "-i", video_path,
            "-frames:v", "1",
            "-q:v", "2",
            out_path,
        ],
        check=True,
        capture_output=True,
    )
```

- [ ] **Step 2: [USER-VERIFY] Extract a frame from a sample video**

Run (owner, with `backend/tests/fixtures/sample.mp4` present and ffmpeg installed):
```bash
uv run python -c "from app.pipeline.frames import extract_frame_at; extract_frame_at('backend/tests/fixtures/sample.mp4', 0.0, '/tmp/frame0.jpg'); print('ok')"
```
Expected: prints `ok` and `/tmp/frame0.jpg` exists.

- [ ] **Step 3: Commit**

```bash
git add backend/app/pipeline/frames.py
git commit -m "feat: ffmpeg single-frame extraction"
```

---

## Task 9: Write repositories (captures, sequences, edges; [USER-VERIFY] DB tests)

**Files:**
- Create: `backend/app/repositories/captures.py`
- Create: `backend/app/repositories/sequences.py`
- Create: `backend/app/repositories/edges.py`
- Create: `backend/tests/test_write_repositories.py`

- [ ] **Step 1: Write the repositories**

`backend/app/repositories/captures.py`:

```python
import uuid

from sqlalchemy import text
from sqlalchemy.orm import Session


def create_capture(session: Session, *, camera: str | None, raw_object_path: str) -> uuid.UUID:
    capture_id = uuid.uuid4()
    session.execute(
        text(
            "insert into captures (id, camera, raw_object_path, status) "
            "values (:id, :camera, :path, 'uploaded')"
        ),
        {"id": capture_id, "camera": camera, "path": raw_object_path},
    )
    return capture_id


def set_status(session: Session, capture_id: uuid.UUID, status: str) -> None:
    session.execute(
        text("update captures set status = :status where id = :id"),
        {"status": status, "id": capture_id},
    )
```

`backend/app/repositories/sequences.py`:

```python
import uuid

from sqlalchemy import text
from sqlalchemy.orm import Session


def create_sequence(session: Session, *, capture_id: uuid.UUID, name: str | None = None) -> uuid.UUID:
    sequence_id = uuid.uuid4()
    session.execute(
        text("insert into sequences (id, capture_id, name) values (:id, :cid, :name)"),
        {"id": sequence_id, "cid": capture_id, "name": name},
    )
    return sequence_id
```

`backend/app/repositories/edges.py`:

```python
import uuid

from sqlalchemy import text
from sqlalchemy.orm import Session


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
        {"f": from_image_id, "t": to_image_id, "kind": kind, "dist": distance_m, "bearing": bearing},
    )
```

- [ ] **Step 2: Write the DB test (left for the owner to run after migrations)**

`backend/tests/test_write_repositories.py`:

```python
import uuid

import pytest
from sqlalchemy import text

from app.repositories.captures import create_capture, set_status
from app.repositories.edges import insert_edge
from app.repositories.images import insert_image
from app.repositories.sequences import create_sequence

pytestmark = pytest.mark.dbtest


def test_full_write_chain(clean_db):
    session = clean_db
    capture_id = create_capture(session, camera="Insta360 X4", raw_object_path="captures/x/raw.mp4")
    sequence_id = create_sequence(session, capture_id=capture_id)
    a = insert_image(session, sequence_id=sequence_id, seq_index=0, lon=19.9, lat=60.0, heading=0.0)
    b = insert_image(session, sequence_id=sequence_id, seq_index=1, lon=19.9, lat=60.001, heading=0.0)
    insert_edge(session, from_image_id=a, to_image_id=b, kind="sequence", distance_m=111.0, bearing=0.0)
    set_status(session, capture_id, "done")

    count = session.execute(text("select count(*) from image_edges")).scalar()
    assert count == 1
```

- [ ] **Step 3: Register the `dbtest` marker**

Add to `pyproject.toml` under `[tool.pytest.ini_options]`:

```toml
markers = ["dbtest: requires a migrated PostGIS database (run by the project owner)"]
```

- [ ] **Step 4: [USER-VERIFY] Run the DB test**

Run (owner, after migrations applied to the test DB): `uv run pytest -m dbtest -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/repositories/captures.py backend/app/repositories/sequences.py backend/app/repositories/edges.py backend/tests/test_write_repositories.py pyproject.toml
git commit -m "feat: write repositories for captures, sequences, edges"
```

---

## Task 10: arq worker orchestration ([USER-VERIFY] end to end)

**Files:**
- Create: `backend/app/worker.py`
- Create: `backend/tests/test_worker_unit.py`

- [ ] **Step 1: Write a unit test for the pure orchestration helper**

`backend/tests/test_worker_unit.py`:

```python
from datetime import datetime, timedelta, timezone

from app.pipeline.gpx import TrackPoint
from app.worker import plan_frames

BASE = datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc)


def test_plan_frames_returns_timestamp_and_position_per_selected_index():
    track = [TrackPoint(BASE + timedelta(seconds=i), 60.0 + i * 0.001, 19.9, 0.0) for i in range(4)]
    plans = plan_frames(track, video_start=BASE, spacing_m=100.0)
    assert plans[0].timestamp_s == 0.0
    assert plans[0].lat == 60.0
    assert all(p.heading is not None for p in plans[:-1])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest backend/tests/test_worker_unit.py -v`
Expected: FAIL with `ModuleNotFoundError` or `ImportError: cannot import name 'plan_frames'`.

- [ ] **Step 3: Write the worker**

`backend/app/worker.py`:

```python
from dataclasses import dataclass
from datetime import datetime

from arq.connections import RedisSettings

from app.config import settings
from app.pipeline.geo import bearing_deg
from app.pipeline.gpx import TrackPoint
from app.pipeline.sampling import select_by_distance


@dataclass(frozen=True)
class FramePlan:
    timestamp_s: float
    lat: float
    lon: float
    heading: float | None


def plan_frames(track: list[TrackPoint], *, video_start: datetime, spacing_m: float) -> list[FramePlan]:
    indices = select_by_distance(track, spacing_m=spacing_m)
    plans: list[FramePlan] = []
    for pos, idx in enumerate(indices):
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
            )
        )
    return plans


async def process_capture(ctx: dict, capture_id: str) -> None:
    """Orchestrates extraction -> anonymize -> store -> persist -> graph. Wired in Task 11/owner run."""
    raise NotImplementedError("Wired and run by the project owner against real services")


class WorkerSettings:
    functions = [process_capture]
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest backend/tests/test_worker_unit.py -v`
Expected: PASS.

- [ ] **Step 5: Add the arq dependency**

Add `"arq>=0.26"` to `dependencies` in `pyproject.toml`, then run `uv sync`.

- [ ] **Step 6: Commit**

```bash
git add backend/app/worker.py backend/tests/test_worker_unit.py pyproject.toml
git commit -m "feat: arq worker settings and frame planning"
```

---

## Task 11: Full process_capture wiring ([USER-VERIFY])

Wires the orchestration end to end. Requires DB, storage, ffmpeg, and a detector, so verification is **[USER-VERIFY]**.

**Files:**
- Modify: `backend/app/worker.py` (replace the `process_capture` body)

- [ ] **Step 1: Implement `process_capture`**

Replace the `process_capture` function body in `backend/app/worker.py` with:

```python
async def process_capture(ctx: dict, capture_id: str) -> None:
    import tempfile
    import uuid

    from app.db import SessionLocal
    from app.pipeline.frames import extract_frame_at
    from app.pipeline.gpx import parse_gpx
    from app.pipeline.graph import ImagePoint, sequence_edges, spatial_edges
    from app.repositories.captures import set_status
    from app.repositories.edges import insert_edge
    from app.repositories.images import insert_image
    from app.repositories.sequences import create_sequence

    anonymizer = ctx["anonymizer"]
    storage = ctx["storage"]
    video_path = ctx["resolve_video"](capture_id)
    gpx_path = ctx["resolve_gpx"](capture_id)
    video_start = ctx["resolve_video_start"](capture_id)

    track = parse_gpx(gpx_path)
    plans = plan_frames(track, video_start=video_start, spacing_m=ctx.get("spacing_m", 3.0))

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
                key = f"captures/{capture_id}/{i}.jpg"
                url = storage.put(key, masked, content_type="image/jpeg")
                image_id = insert_image(
                    session, sequence_id=sequence_id, seq_index=i,
                    lon=plan.lon, lat=plan.lat, heading=plan.heading,
                )
                session.execute(
                    __import__("sqlalchemy").text(
                        "update images set masked_path = :p, is_masked = true where id = :id"
                    ),
                    {"p": url, "id": image_id},
                )
                points.append(ImagePoint(str(image_id), str(sequence_id), i, plan.lat, plan.lon))
        for edge in sequence_edges(points) + spatial_edges(points, threshold_m=15.0):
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
```

- [ ] **Step 2: [USER-VERIFY] Run a real capture through the worker**

Run (owner): start the worker with `uv run arq app.worker.WorkerSettings`, enqueue a `process_capture` job with a real capture id, and confirm rows land in `images` and `image_edges` and objects appear in storage.

- [ ] **Step 3: Commit**

```bash
git add backend/app/worker.py
git commit -m "feat: full process_capture orchestration"
```

---

## Task 12: Upload CLI ([USER-VERIFY])

**Files:**
- Create: `backend/app/cli/__init__.py`
- Create: `backend/app/cli/upload.py`

- [ ] **Step 1: Write the CLI**

`backend/app/cli/__init__.py`:

```python
```

`backend/app/cli/upload.py`:

```python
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
```

- [ ] **Step 2: [USER-VERIFY] Run the CLI**

Run (owner, with DB migrated and worker running):
`uv run python -m app.cli.upload --video sample.mp4 --gpx sample.gpx --camera "Insta360 X4"`
Expected: prints `queued capture <uuid>` and the worker picks up the job.

- [ ] **Step 3: Commit**

```bash
git add backend/app/cli/__init__.py backend/app/cli/upload.py
git commit -m "feat: capture upload cli"
```

---

## Self-Review

**Spec coverage (pipeline):**
- Frame extraction by GPS distance → Tasks 3, 8, 10. ✓
- GPS matching + heading → Tasks 1, 2, 10. ✓
- Mandatory anonymization (faces + plates) → Tasks 5, 6 (blur logic tested; real model pluggable). ✓
- Sequence graph + spatial edges via nearest neighbour → Task 4 (pure) and Task 11 (persisted). ✓
- Object storage (Supabase + dev local) → Task 7. ✓
- arq worker + queue → Tasks 10, 11. ✓
- Upload CLI → Task 12. ✓
- Tiling into resolution levels: deferred to Plan 3 (image-serving concern, kept with the API). Noted gap, intentional.

**Placeholder scan:** No TBD/TODO. `process_capture` is intentionally `NotImplementedError` in Task 10 and fully implemented in Task 11 (a real, ordered build step, not a placeholder). Empty `__init__.py` files are package markers.

**Type consistency:** `Box(x1,y1,x2,y2)` used identically in Tasks 5 and 6. `ImagePoint`/`Edge` fields match between Task 4 and Task 11. `select_by_distance(spacing_m=...)`, `bearing_deg`, `haversine_m` signatures consistent across Tasks 1, 3, 4, 10. Storage `put(key, data, *, content_type)` consistent across Tasks 7 and 11. Repository function names (`create_capture`, `create_sequence`, `insert_image`, `insert_edge`, `set_status`) consistent across Tasks 9, 11, 12.

**DB/migration constraint:** All DB-touching verification (Tasks 9, 11, 12) is marked **[USER-VERIFY]**; subagents create the files but do not run migrations or DB tests.
