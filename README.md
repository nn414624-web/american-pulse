
# 🇺🇸 American Pulse

### What's Trending. What's Next.

American Pulse is an automated YouTube content production project focused on US trends, technology, business and documentary storytelling.

## Features

- Automated video production workflow
- American English narration
- Automatic thumbnail generation
- FFmpeg video rendering
- Video validation
- GitHub Actions integration
- Free and open-source production tools

## Project Structure

```text
american-pulse/
├── .github/
│   └── workflows/
│       └── production.yml
├── producer/
│   ├── main.py
│   ├── renderer.py
│   └── requirements.txt
├── README.md
└── .gitignore
```

## Requirements

- Python 3.11+
- FFmpeg
- eSpeak NG
- GitHub account

## Run Locally

Install dependencies:

```bash
pip install -r producer/requirements.txt
```

Install FFmpeg and eSpeak NG separately.

Set your production inputs:

```bash
export AP_TOPIC="The Future of Artificial Intelligence"

export AP_SCRIPT="Insert your original, researched and fact-checked narration script here. This script should provide meaningful information, context and original commentary for the audience."
```

Run:

```bash
cd producer
python main.py
```

## GitHub Actions

1. Open the repository.
2. Select Actions.
3. Select American Pulse Video Production.
4. Click Run workflow.
5. Enter a video topic and original narration script.
6. Run the workflow.
7. Download the production artifact.

## Output

```text
producer/output/
├── script.txt
├── voice.wav
├── thumbnail.png
├── video.mp4
└── production_report.json
```

## Brand Identity

Channel: American Pulse

Tagline: What's Trending. What's Next.

Target market: United States

Language: American English

## Safety and Publishing

All generated scripts require factual and copyright review.

The initial version does not automatically upload videos to YouTube.

Only reviewed and approved content should be published.

## Infrastructure

This project uses free and open-source software.

Cloud and CI services remain subject to their respective free-tier limits.

---

American Pulse  
What's Trending. What's Next.
