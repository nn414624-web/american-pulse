
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)

WIDTH = 1280
HEIGHT = 720

NAVY = "#101C35"
RED = "#D62828"
WHITE = "#FFFFFF"


def run_command(command):
    subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True
    )


def get_font(size):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"
    ]

    for path in paths:
        if Path(path).exists():
            return ImageFont.truetype(path, size)

    return ImageFont.load_default()


def wrap_text(text, font, draw, max_width):
    words = text.split()
    lines = []
    current = ""

    for word in words:
        candidate = (current + " " + word).strip()

        if draw.textbbox((0, 0), candidate, font=font)[2] > max_width:
            if current:
                lines.append(current)
            current = word
        else:
            current = candidate

    if current:
        lines.append(current)

    return lines


def create_thumbnail(title):
    image = Image.new("RGB", (WIDTH, HEIGHT), NAVY)
    draw = ImageDraw.Draw(image)

    # Decorative red accent
    draw.rectangle((0, 0, 18, HEIGHT), fill=RED)

    # Brand heading
    brand_font = get_font(35)
    draw.text(
        (65, 55),
        "AMERICAN PULSE",
        fill=RED,
        font=brand_font
    )

    # Main title
    title_font = get_font(65)
    lines = wrap_text(title, title_font, draw, 1120)

    y = 235

    for line in lines[:3]:
        draw.text(
            (65, y),
            line,
            fill=WHITE,
            font=title_font
        )
        y += 90

    # Bottom branding
    draw.rectangle(
        (0, 650, WIDTH, HEIGHT),
        fill=RED
    )

    footer_font = get_font(25)

    draw.text(
        (65, 670),
        "WHAT'S TRENDING. WHAT'S NEXT.",
        fill=WHITE,
        font=footer_font
    )

    path = OUTPUT_DIR / "thumbnail.png"
    image.save(path, quality=95)

    return path


def create_voiceover(script):
    script_path = OUTPUT_DIR / "script.txt"
    audio_path = OUTPUT_DIR / "voice.wav"

    script_path.write_text(script, encoding="utf-8")

    run_command([
        "espeak-ng",
        "-v", "en-us",
        "-s", "145",
        "-a", "160",
        "-f", str(script_path),
        "-w", str(audio_path)
    ])

    if not audio_path.exists() or audio_path.stat().st_size == 0:
        raise RuntimeError("Voice generation failed")

    return audio_path


def create_video(audio_path, thumbnail_path, filename="american-pulse.mp4"):
    video_path = OUTPUT_DIR / filename

    run_command([
        "ffmpeg",
        "-y",
        "-loop", "1",
        "-framerate", "25",
        "-i", str(thumbnail_path),
        "-i", str(audio_path),
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-tune", "stillimage",
        "-c:a", "aac",
        "-b:a", "128k",
        "-pix_fmt", "yuv420p",
        "-shortest",
        "-movflags", "+faststart",
        str(video_path)
    ])

    if not video_path.exists() or video_path.stat().st_size == 0:
        raise RuntimeError("Video rendering failed")

    return video_path


def validate_video(video_path):
    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries",
            "format=duration,size:stream=codec_type,width,height",
            "-of", "json",
            str(video_path)
        ],
        check=True,
        capture_output=True,
        text=True
    )

    import json
    data = json.loads(result.stdout)

    duration = float(data["format"]["duration"])
    streams = data.get("streams", [])

    has_video = any(
        stream.get("codec_type") == "video"
        for stream in streams
    )

    has_audio = any(
        stream.get("codec_type") == "audio"
        for stream in streams
    )

    if duration < 5:
        raise RuntimeError("Video is too short")

    if not has_video or not has_audio:
        raise RuntimeError("Missing video or audio stream")

    return {
        "valid": True,
        "duration_seconds": round(duration, 2),
        "has_video": has_video,
        "has_audio": has_audio,
        "file_size": int(data["format"]["size"])
    }
