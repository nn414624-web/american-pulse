
import json
import os
import re
import sys
from pathlib import Path

from renderer import (
    create_thumbnail,
    create_voiceover,
    create_video,
    validate_video
)

from transcriber import (
    transcribe_audio,
    create_srt,
    validate_subtitles
)

BRAND = "American Pulse"
TAGLINE = "What's Trending. What's Next."

OUTPUT = Path("output")
OUTPUT.mkdir(exist_ok=True)


def clean_filename(text):
    text = re.sub(r"[^a-zA-Z0-9-]+", "-", text)
    return text.strip("-").lower()[:60] or "american-pulse"


def load_plan():
    topic = os.environ.get("AP_TOPIC", "").strip()
    script = os.environ.get("AP_SCRIPT", "").strip()

    if not topic or not script:
        raise ValueError("Topic and script are required.")

    if len(topic) > 100:
        raise ValueError("Topic is too long.")

    if len(script) < 100 or len(script) > 30000:
        raise ValueError("Script must contain 100–30000 characters.")

    return {
        "title": topic,
        "topic": topic,
        "script": script
    }


def main():
    print("=" * 50)
    print(BRAND)
    print(TAGLINE)
    print("=" * 50)

    plan = load_plan()

    title = plan["title"]
    script = plan["script"]

    print("1. Creating thumbnail...")
    thumbnail = create_thumbnail(title)

    print("2. Generating Piper narration...")
    audio = create_voiceover(script)

    print("3. Transcribing narration with Whisper...")
    segments = transcribe_audio(audio)

    print("4. Validating subtitle timing...")
    subtitle_report = validate_subtitles(segments)

    print("5. Creating SRT subtitles...")
    subtitles = create_srt(segments)

    print("6. Rendering captioned video...")
    video = create_video(
        script,
        title,
        audio,
        subtitles
    )

    filename = clean_filename(title)
    final_video = OUTPUT / f"{filename}.mp4"

    video.replace(final_video)

    print("7. Validating final MP4...")
    video_report = validate_video(final_video)

    report = {
        "channel": BRAND,
        "tagline": TAGLINE,
        "title": title,
        "topic": plan["topic"],
        "status": "production_completed",
        "video": str(final_video),
        "thumbnail": str(thumbnail),
        "audio": str(audio),
        "subtitles": str(subtitles),
        "voice_engine": "Piper",
        "transcription_engine": "Faster Whisper",
        "subtitle_validation": subtitle_report,
        "video_validation": video_report,
        "publishing_status": "not_uploaded"
    }

    report_path = OUTPUT / "production_report.json"

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print(json.dumps(report, indent=2))

    print("AMERICAN PULSE PRODUCTION SUCCESSFUL")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"PRODUCTION FAILED: {error}")
        sys.exit(1)
