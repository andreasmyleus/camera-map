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
