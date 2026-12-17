
from pathlib import Path
from faster_whisper import WhisperModel

OUTPUT = Path("output")
OUTPUT.mkdir(exist_ok=True)


def transcribe_audio(audio_path):
    print("Loading Whisper speech recognition model...")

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
                "start": float(segment.start),
                "end": float(segment.end),
                "text": text
            })

    if not results:
        raise RuntimeError("Whisper could not detect any speech.")

    print(
        f"Transcription complete. "
        f"Detected language: {info.language}"
    )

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
        f"{hours:02}:"
        f"{minutes:02}:"
        f"{secs:02},"
        f"{milliseconds:03}"
    )


def create_srt(segments):
    subtitle_path = OUTPUT / "subtitles.srt"

    with subtitle_path.open(
        "w",
        encoding="utf-8"
    ) as file:

        for index, segment in enumerate(segments, 1):
            file.write(
                f"{index}\n"
                f"{format_timestamp(segment['start'])} --> "
                f"{format_timestamp(segment['end'])}\n"
                f"{segment['text']}\n\n"
            )

    print(f"Subtitle file created: {subtitle_path}")

    return subtitle_path


def validate_subtitles(segments):
    if not segments:
        raise RuntimeError("Subtitle list is empty.")

    previous_start = -1

    for segment in segments:
        if segment["start"] < 0:
            raise RuntimeError("Negative subtitle timestamp.")

        if segment["end"] <= segment["start"]:
            raise RuntimeError("Invalid subtitle duration.")

        if segment["start"] < previous_start:
            raise RuntimeError("Subtitle timestamps are out of order.")

        if not segment["text"].strip():
            raise RuntimeError("Empty subtitle text.")

        previous_start = segment["start"]

    return {
        "valid": True,
        "subtitle_count": len(segments)
    }
