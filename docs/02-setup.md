# 02. Setup

## Requirements

- Python 3.9+
- ffmpeg
- (Recommended) GPU or Apple Silicon MPS

## Local Setup

```bash
cd /Users/chulhunyou/23.AI/vibe
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
```

## Install ffmpeg (macOS)

```bash
brew install ffmpeg
```

## VibeVoice Package Setup

This repository already contains the `VibeVoice/` directory, so no separate clone is required.
If needed, verify there are no dependency conflicts with other installed packages.

## Environment Check

```bash
python -c "import torch, gradio; print(torch.__version__, gradio.__version__)"
ffmpeg -version | head -n 1
```

## Pre-run Checklist

- Ensure `.venv` is activated
- Ensure port `7860` is free
- Ensure microphone permissions are granted in browser/OS
