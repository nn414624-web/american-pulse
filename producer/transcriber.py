
import subprocess
from pathlib import Path

from faster_whisper import WhisperModel

OUTPUT = Path("output")
OUTPUT.mkdir(exist_ok=True)


def transcribe_audio(audio_path):
    model = WhisperModel(
        "base",
        device="cpu",
        compute_type="int8"
    )

    segments, info = model.transcribe(
        str(audio_path),
        beam_size=3,
        vad_filter=True
    )

    results = []

    for segment in segments:
        text = segment.text.strip()

        if text:
            results.append({
                "start": segment.start,
                "end": segment.end,
                "text": text
            })

    if not results:
        raise RuntimeError("No speech detected")

    return results


def format_timestamp(seconds):
    milliseconds = int(round(seconds * 1000))

    hours = milliseconds // 3600000
    milliseconds %= 3600000

    minutes = milliseconds // 60000
    milliseconds %= 60000

    secs = milliseconds // 1000
    milliseconds %= 1000

    return (
        f"{hours:02}:{minutes:02}:"
        f"{secs:02},{milliseconds:03}"
    )


def create_srt(segments):
    path = OUTPUT / "subtitles.srt"

    with path.open("w", encoding="utf-8") as file:
        for index, segment in enumerate(segments, 1):
            file.write(
                f"{index}\n"
                f"{format_timestamp(segment['start'])} --> "
                f"{format_timestamp(segment['end'])}\n"
                f"{segment['text']}\n\n"
            )

    return path


def validate_subtitles(segments):
    previous_end = 0

    for segment in segments:
        if segment["start"] < previous_end:
            raise RuntimeError("Overlapping subtitle timing")

        if segment["end"] <= segment["start"]:
            raise RuntimeError("Invalid subtitle duration")

        if not segment["text"].strip():
            raise RuntimeError("Empty subtitle")

        previous_end = segment["end"]

    return True
