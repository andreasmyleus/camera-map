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
