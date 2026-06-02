from datetime import UTC, datetime, timedelta

from app.pipeline.gpx import TrackPoint
from app.worker import plan_frames

BASE = datetime(2026, 6, 1, 10, 0, 0, tzinfo=UTC)


def test_plan_frames_returns_timestamp_and_position_per_selected_index():
    track = [TrackPoint(BASE + timedelta(seconds=i), 60.0 + i * 0.001, 19.9, 0.0) for i in range(4)]
    plans = plan_frames(track, video_start=BASE, spacing_m=100.0)
    assert plans[0].timestamp_s == 0.0
    assert plans[0].lat == 60.0
    assert all(p.heading is not None for p in plans[:-1])
