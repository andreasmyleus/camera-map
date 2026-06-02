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
