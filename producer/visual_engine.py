
import subprocess
import math
from pathlib import Path


def render_motion_scene(image_path, duration, output_path):
    image_path = Path(image_path)
    output_path = Path(output_path)

    frames = max(25, math.ceil(duration * 25))

    command = [
        "ffmpeg",
        "-y",
        "-loop", "1",
        "-i", str(image_path),
        "-vf",
        (
            f"zoompan="
            f"z='min(zoom+0.0005,1.08)':"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"d={frames}:"
            f"s=1920x1080:"
            f"fps=25,"
            f"format=yuv420p"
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
        raise RuntimeError("Motion scene rendering failed")

    return output_path
