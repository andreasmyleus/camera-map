from app.pipeline.geo import haversine_m
from app.pipeline.gpx import TrackPoint


def select_by_distance(track: list[TrackPoint], *, spacing_m: float) -> list[int]:
    """Return indices into `track`, keeping the first and one point per `spacing_m` travelled."""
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
