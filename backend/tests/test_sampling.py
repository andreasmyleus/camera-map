from datetime import UTC, datetime, timedelta

from app.pipeline.gpx import TrackPoint
from app.pipeline.sampling import select_by_distance

BASE = datetime(2026, 6, 1, 10, 0, 0, tzinfo=UTC)


def _track(n: int, step_deg: float) -> list[TrackPoint]:
    return [
        TrackPoint(BASE + timedelta(seconds=i), 60.0 + i * step_deg, 19.9, 0.0) for i in range(n)
    ]


def test_selects_points_spaced_by_distance():
    # ~111 m per 0.001 deg lat; with 0.0005 deg steps (~55 m), spacing 100 m keeps every 2nd point.
    track = _track(6, 0.0005)
    selected = select_by_distance(track, spacing_m=100.0)
    # Always includes the first point, and points whose cumulative distance crosses each 100 m mark.
    assert selected[0] == 0
    assert len(selected) < len(track)
    assert selected == sorted(selected)
