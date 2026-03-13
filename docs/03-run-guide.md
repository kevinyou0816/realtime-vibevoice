# 03. Run Guide

## Basic Run

```bash
python app.py
```

## Auto-load + Share Link

```bash
python app.py --autoload --share
```

## Debug Log Mode

```bash
python app.py --autoload --share --debug-asr
```

## CLI Options

- `--model_path`: model ID or local path (default: `microsoft/VibeVoice-ASR`)
- `--device`: `auto|cuda|mps|cpu`
- `--port`: server port (default: `7860`)
- `--share`: generate Gradio public link
- `--autoload`: auto-load model on startup
- `--debug-asr`: streaming/queue/worker debug logs

## UI Usage Flow

1. Load model
2. In the `🎤 Real-time Microphone` tab, start recording
3. When you stop speaking, transcription happens automatically
4. Check queue/latency in the `🩺 Runtime Status` panel

## File Transcription

1. Switch to the `📁 File Upload` tab
2. Upload a file and click `▶️ Start Transcription`
3. Review the resulting text
