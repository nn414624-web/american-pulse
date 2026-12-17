
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUTPUT = Path("output")
SCENES = OUTPUT / "scenes"

WIDTH, HEIGHT = 1920, 1080
NAVY = "#101C35"
RED = "#D62828"
WHITE = "#FFFFFF"


def run(command):
    subprocess.run(command, check=True)


def font(size):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    return ImageFont.truetype(path, size)


def wrap(text, draw, selected_font, width):
    lines = []
    current = ""

    for word in text.split():
        candidate = (current + " " + word).strip()

        if draw.textbbox((0, 0), candidate, font=selected_font)[2] > width:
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
    draw.text((65, 55), "AMERICAN PULSE", font=font(36), fill=RED)

    selected_font = font(65)
    lines = wrap(title, draw, selected_font, 1120)

    y = 240
    for line in lines[:3]:
        draw.text((65, y), line, font=selected_font, fill=WHITE)
        y += 90

    draw.rectangle((0, 650, 1280, 720), fill=RED)
    draw.text(
        (65, 670),
        "WHAT'S TRENDING. WHAT'S NEXT.",
        font=font(25),
        fill=WHITE
    )

    path = OUTPUT / "thumbnail.png"
    image.save(path)
    return path


def create_voiceover(script):
    model = Path("voice.onnx")

    if not model.exists():
        raise RuntimeError("Piper voice model is missing")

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

    return audio


def audio_duration(audio):
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio)
        ],
        capture_output=True,
        text=True,
        check=True
    )
    return float(result.stdout.strip())


def timestamp(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return (
        f"{hours:02}:"
        f"{minutes:02}:"
        f"{int(secs):02},"
        f"{int((secs % 1) * 1000):03}"
    )


def create_subtitles(paragraphs, duration):
    total_words = sum(len(p.split()) for p in paragraphs)
    current = 0.0
    entries = []

    for index, paragraph in enumerate(paragraphs, 1):
        words = len(paragraph.split())
        segment_duration = duration * words / max(total_words, 1)

        start = current
        end = min(duration, current + segment_duration)
        current = end

        # Split long paragraphs into readable caption lines.
        words_list = paragraph.split()
        chunks = [
            " ".join(words_list[i:i + 8])
            for i in range(0, len(words_list), 8)
        ]

        chunk_duration = (end - start) / max(len(chunks), 1)

        for chunk_index, chunk in enumerate(chunks):
            chunk_start = start + chunk_index * chunk_duration
            chunk_end = min(end, chunk_start + chunk_duration)

            entries.append(
                f"{len(entries) + 1}\n"
                f"{timestamp(chunk_start)} --> "
                f"{timestamp(chunk_end)}\n"
                f"{chunk}\n"
            )

    path = OUTPUT / "subtitles.srt"
    path.write_text("\n".join(entries), encoding="utf-8")
    return path


def create_scene(paragraph, index, title):
    image = Image.new("RGB", (WIDTH, HEIGHT), NAVY)
    draw = ImageDraw.Draw(image)

    draw.rectangle((0, 0, 18, HEIGHT), fill=RED)

    draw.text(
        (100, 80),
        "AMERICAN PULSE",
        font=font(42),
        fill=RED
    )

    draw.text(
        (100, 180),
        title[:65],
        font=font(38),
        fill="#B9C6DA"
    )

    selected_font = font(64)
    lines = wrap(paragraph, draw, selected_font, 1650)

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
        font=font(27),
        fill=WHITE
    )

    path = SCENES / f"scene_{index:03}.png"
    image.save(path)
    return path


def create_video(script, title, audio):
    SCENES.mkdir(parents=True, exist_ok=True)

    paragraphs = [
        p.strip()
        for p in script.split("\n")
        if len(p.strip()) > 20
    ]

    if not paragraphs:
        raise ValueError("No usable script paragraphs")

    duration = audio_duration(audio)
    total_words = sum(len(p.split()) for p in paragraphs)

    concat_file = OUTPUT / "scenes.txt"
    lines = []

    for index, paragraph in enumerate(paragraphs, 1):
        scene = create_scene(paragraph, index, title)
        scene_duration = (
            duration * len(paragraph.split()) / max(total_words, 1)
        )

        lines.extend([
            f"file '{scene.resolve()}'",
            f"duration {scene_duration:.3f}"
        ])

    lines.append(f"file '{scene.resolve()}'")

    concat_file.write_text("\n".join(lines), encoding="utf-8")

    subtitles = create_subtitles(paragraphs, duration)
    video = OUTPUT / "american-pulse.mp4"

    subtitle_path = str(subtitles.resolve()).replace("\\", "/")
    subtitle_path = subtitle_path.replace(":", "\\:")

    run([
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-i", str(audio),
        "-vf",
        f"subtitles='{subtitle_path}':"
        "force_style='FontName=DejaVu Sans,FontSize=22,"
        "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
        "BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=55'",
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
            "ffprobe", "-v", "error",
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

    has_video = any(s.get("codec_type") == "video" for s in streams)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)

    width = next(
        (s.get("width") for s in streams if s.get("codec_type") == "video"),
        0
    )
    height = next(
        (s.get("height") for s in streams if s.get("codec_type") == "video"),
        0
    )

    duration = float(data["format"]["duration"])

    if duration < 5 or not has_video or not has_audio:
        raise RuntimeError("Video validation failed")

    if width != 1920 or height != 1080:
        raise RuntimeError("Unexpected video resolution")

    return {
        "valid": True,
        "duration_seconds": round(duration, 2),
        "resolution": f"{width}x{height}",
        "has_audio": has_audio,
        "has_video": has_video,
        "file_size": int(data["format"]["size"])
    }
