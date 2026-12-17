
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

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)


def clean_filename(text):
    text = re.sub(r"[^a-zA-Z0-9-]+", "-", text)
    return text.strip("-").lower()[:60] or "video"


def load_production_plan():
    plan_path = Path("production_plan.json")

    if plan_path.exists():
        plan = json.loads(
            plan_path.read_text(encoding="utf-8")
        )

        if plan.get("status") != "approved_for_production":
            raise ValueError(
                "Production plan must have status "
                "'approved_for_production'."
            )

        return plan

    # GitHub workflow manual inputs
    topic = os.environ.get("AP_TOPIC", "").strip()
    script = os.environ.get("AP_SCRIPT", "").strip()

    if not topic or not script:
        raise ValueError(
            "Provide AP_TOPIC and AP_SCRIPT "
            "through workflow inputs or production_plan.json."
        )

    if len(script) < 100:
        raise ValueError("Script must contain at least 100 characters.")

    return {
        "title": topic,
        "topic": topic,
        "script": script,
        "status": "approved_for_production"
    }


def main():
    print("=" * 50)
    print(BRAND)
    print(TAGLINE)
    print("=" * 50)

    plan = load_production_plan()

    title = plan["title"].strip()
    script = plan["script"].strip()

    if len(title) > 100:
        raise ValueError("Video title must be 100 characters or less.")

    if len(script) > 30000:
        raise ValueError("Script exceeds the initial production limit.")

    if not title or not script:
        raise ValueError("Title and script are required.")

    filename = clean_filename(title)

    print("Step 1: Generating thumbnail")
    thumbnail = create_thumbnail(title)

    print("Step 2: Generating narration")
    audio = create_voiceover(script)

    print("Step 3: Rendering video")
    video = create_video(
        audio,
        thumbnail,
        filename=f"{filename}.mp4"
    )

    print("Step 4: Validating video")
    report = validate_video(video)

    report.update({
        "channel": BRAND,
        "tagline": TAGLINE,
        "title": title,
        "topic": plan.get("topic", title),
        "video": str(video),
        "thumbnail": str(thumbnail),
        "status": "production_completed",
        "publishing_status": "not_uploaded"
    })

    report_path = OUTPUT_DIR / "production_report.json"

    report_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print(json.dumps(report, indent=2))
    print("American Pulse production completed successfully.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"PRODUCTION FAILED: {error}")
        sys.exit(1)
