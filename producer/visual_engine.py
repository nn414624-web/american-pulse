
import math
import subprocess
from pathlib import Path


def render_motion_scene(image_path, duration, output_path):
    image_path = Path(image_path)
    output_path = Path(output_path)

    if duration <= 0:
        raise ValueError("Scene duration must be positive.")

    frames = max(25, math.ceil(duration * 25))

    command = [
        "ffmpeg",
        "-y",
        "-loop", "1",
        "-i", str(image_path),
        "-vf",
        (
            "zoompan="
            "z='min(zoom+0.0005,1.08)':"
            "x='iw/2-(iw/zoom/2)':"
            "y='ih/2-(ih/zoom/2)':"
            f"d={frames}:"
            "s=1920x1080:"
            "fps=25,"
            "format=yuv420p"
        ),
        "-frames:v", str(frames),
        "-an",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        str(output_path)
    ]

    subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True
    )

    if not output_path.exists() or output_path.stat().st_size == 0:
        raise RuntimeError(
            "Motion scene rendering failed."
        )

    return output_path
