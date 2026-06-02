from datetime import UTC, datetime

from app.pipeline.gpx import parse_gpx


def test_parse_gpx_reads_all_points():
    points = parse_gpx("backend/tests/fixtures/sample.gpx")
    assert len(points) == 3
    assert points[0].lat == 60.1000
    assert points[0].lon == 19.9000
    assert points[0].ele == 5.0
    assert points[0].time == datetime(2026, 6, 1, 10, 0, 0, tzinfo=UTC)
