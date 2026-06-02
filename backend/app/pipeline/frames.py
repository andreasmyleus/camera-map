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
