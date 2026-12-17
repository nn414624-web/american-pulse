
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUTPUT = Path("output")
SCENES = OUTPUT / "scenes"

WIDTH = 1920
HEIGHT = 1080

NAVY = "#101C35"
RED = "#D62828"
WHITE = "#FFFFFF"


def run(command):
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


def wrap_text(text, draw, selected_font, max_width):
    lines = []
    current = ""

    for word in text.split():
        candidate = (current + " " + word).strip()

        if draw.textbbox(
            (0, 0),
            candidate,
            font=selected_font
        )[2] > max_width:

            if current:
                lines.append(current)

            current = word
        else:
            current = candidate

    if current:
        lines.append(current)

    return lines


def create_thumbnail(title):
    image = Image.new("RGB", (1280, 720), NAVY)
    draw = ImageDraw.Draw(image)

    draw.rectangle((0, 0, 16, 720), fill=RED)

    draw.text(
        (65, 55),
        "AMERICAN PULSE",
        font=get_font(36),
        fill=RED
    )

    selected_font = get_font(65)
    lines = wrap_text(
        title,
        draw,
        selected_font,
        1120
    )

    y = 240

    for line in lines[:3]:
        draw.text(
            (65, y),
            line,
            font=selected_font,
            fill=WHITE
        )
        y += 90

    draw.rectangle((0, 650, 1280, 720), fill=RED)

    draw.text(
        (65, 670),
        "WHAT'S TRENDING. WHAT'S NEXT.",
        font=get_font(25),
        fill=WHITE
    )

    path = OUTPUT / "thumbnail.png"
    image.save(path)

    return path


def create_voiceover(script):
    model = Path("voice.onnx")

    if not model.exists():
        raise RuntimeError("Piper voice model is missing.")

    audio = OUTPUT / "voice.wav"

    subprocess.run(
        [
            "piper",
            "--model", str(model.resolve()),
            "--output_file", str(audio.resolve())
        ],
        input=script,
        text=True,
        check=True
    )

    if not audio.exists() or audio.stat().st_size == 0:
        raise RuntimeError("Piper voice generation failed.")

    return audio


def audio_duration(audio):
    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio)
        ],
        capture_output=True,
        text=True,
        check=True
    )

    return float(result.stdout.strip())


def create_scene(paragraph, index, title):
    image = Image.new("RGB", (WIDTH, HEIGHT), NAVY)
    draw = ImageDraw.Draw(image)

    draw.rectangle((0, 0, 18, HEIGHT), fill=RED)

    draw.text(
        (100, 80),
        "AMERICAN PULSE",
        font=get_font(42),
        fill=RED
    )

    draw.text(
        (100, 180),
        title[:65],
        font=get_font(38),
        fill="#B9C6DA"
    )

    selected_font = get_font(64)

    lines = wrap_text(
        paragraph,
        draw,
        selected_font,
        1650
    )

    y = 390 - (min(len(lines), 5) * 42)

    for line in lines[:5]:
        draw.text(
            (100, y),
            line,
            font=selected_font,
            fill=WHITE
        )
        y += 95

    draw.rectangle((0, 1010, WIDTH, HEIGHT), fill=RED)

    draw.text(
        (100, 1030),
        "WHAT'S TRENDING. WHAT'S NEXT.",
        font=get_font(27),
        fill=WHITE
    )

    path = SCENES / f"scene_{index:03}.png"
    image.save(path)

    return path


def create_video(script, title, audio, subtitle_path):
    SCENES.mkdir(parents=True, exist_ok=True)

    paragraphs = [
        paragraph.strip()
        for paragraph in script.split("\n")
        if len(paragraph.strip()) > 20
    ]

    if not paragraphs:
        raise ValueError("No usable script paragraphs.")

    duration = audio_duration(audio)

    total_words = sum(
        len(paragraph.split())
        for paragraph in paragraphs
    )

    concat_file = OUTPUT / "scenes.txt"
    concat_lines = []

    last_scene = None

    for index, paragraph in enumerate(paragraphs, 1):
        scene = create_scene(
            paragraph,
            index,
            title
        )

        last_scene = scene

        scene_duration = (
            duration *
            len(paragraph.split()) /
            max(total_words, 1)
        )

        concat_lines.extend([
            f"file '{scene.resolve()}'",
            f"duration {scene_duration:.3f}"
        ])

    concat_lines.append(
        f"file '{last_scene.resolve()}'"
    )

    concat_file.write_text(
        "\n".join(concat_lines),
        encoding="utf-8"
    )

    video = OUTPUT / "american-pulse.mp4"

    subtitle_path = str(
        subtitle_path.resolve()
    ).replace("\\", "/")

    subtitle_path = subtitle_path.replace(":", "\\:")

    run([
        "ffmpeg",
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-i", str(audio),
        "-vf",
        (
            f"subtitles='{subtitle_path}':"
            "force_style='FontName=DejaVu Sans,"
            "FontSize=22,"
            "PrimaryColour=&H00FFFFFF,"
            "OutlineColour=&H00000000,"
            "BorderStyle=1,"
            "Outline=2,"
            "Shadow=1,"
            "Alignment=2,"
            "MarginV=55'"
        ),
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "128k",
        "-shortest",
        "-movflags", "+faststart",
        str(video)
    ])

    return video


def validate_video(video):
    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries",
            "format=duration,size:stream=codec_type,width,height",
            "-of", "json",
            str(video)
        ],
        capture_output=True,
        text=True,
        check=True
    )

    data = json.loads(result.stdout)
    streams = data.get("streams", [])

    video_stream = next(
        (
            stream for stream in streams
            if stream.get("codec_type") == "video"
        ),
        None
    )

    audio_stream = next(
        (
            stream for stream in streams
            if stream.get("codec_type") == "audio"
        ),
        None
    )

    duration = float(data["format"]["duration"])

    if duration < 5 or not video_stream or not audio_stream:
        raise RuntimeError("Video validation failed.")

    return {
        "valid": True,
        "duration_seconds": round(duration, 2),
        "resolution": (
            f"{video_stream['width']}x{video_stream['height']}"
        ),
        "has_audio": True,
        "has_video": True,
        "file_size": int(data["format"]["size"])
    }
