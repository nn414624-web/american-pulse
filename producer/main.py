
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

BRAND = "American Pulse"
TAGLINE = "What's Trending. What's Next."

OUTPUT = Path("output")
OUTPUT.mkdir(exist_ok=True)


def clean_filename(text):
    text = re.sub(r"[^a-zA-Z0-9-]+", "-", text)
    return text.strip("-").lower()[:60] or "american-pulse"


def load_plan():
    path = Path("production_plan.json")

    if path.exists():
        plan = json.loads(path.read_text(encoding="utf-8"))

        if plan.get("status") != "approved_for_production":
            raise ValueError(
                "Plan must be approved before production."
            )

        return plan

    topic = os.environ.get("AP_TOPIC", "").strip()
    script = os.environ.get("AP_SCRIPT", "").strip()

    if not topic or not script:
        raise ValueError("Topic and script are required.")

    return {
        "title": topic,
        "topic": topic,
        "script": script,
        "status": "approved_for_production"
    }


def main():
    print(f"Starting {BRAND} production")

    plan = load_plan()

    title = plan["title"].strip()
    script = plan["script"].strip()

    if not title or not script:
        raise ValueError("Title and script cannot be empty.")

    if len(title) > 100:
        raise ValueError("Title is too long.")

    if len(script) < 100 or len(script) > 30000:
        raise ValueError("Script must contain 100–30000 characters.")

    filename = clean_filename(title)

    print("1. Creating thumbnail...")
    thumbnail = create_thumbnail(title)

    print("2. Generating Piper narration...")
    audio = create_voiceover(script)

    print("3. Creating dynamic scenes and subtitles...")
    video = create_video(script, title, audio)

    final_video = OUTPUT / f"{filename}.mp4"

    if video != final_video:
        video.replace(final_video)

    print("4. Validating video...")
    report = validate_video(final_video)

    report.update({
        "channel": BRAND,
        "tagline": TAGLINE,
        "title": title,
        "topic": plan.get("topic", title),
        "video": str(final_video),
        "thumbnail": str(thumbnail),
        "subtitle_file": "output/subtitles.srt",
        "voice_engine": "Piper",
        "status": "production_completed",
        "publishing_status": "not_uploaded",
        "subtitle_timing": "estimated_from_script_word_counts"
    })

    (OUTPUT / "production_report.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print(json.dumps(report, indent=2))
    print("American Pulse production completed.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"PRODUCTION FAILED: {error}")
        sys.exit(1)
