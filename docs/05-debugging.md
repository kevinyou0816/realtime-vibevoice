# 05. Debugging Guide

## 1) Enable Debug Mode

```bash
python app.py --autoload --share --debug-asr
```

## 2) Interpreting Logs

### Normal Flow

1. `worker thread started`
2. `stream chunk processed ...`
3. `utterance completed ...`
4. `worker dequeued utterance ...`
5. `worker transcription done ...`

### Abnormal Patterns

- `stream chunk processed` repeats, but no `utterance completed`
  - Utterance end condition not met
  - Microphone input level is low or silence segments are too short

- `utterance completed` appears, but no `worker dequeued`
  - Worker not running or queue consumption stopped

- `worker dequeued` followed by `transcription failed`
  - Potential model/device/memory/dependency error

## 3) Using the Status Panel

In the `🩺 Runtime Status` panel, check:

- If `queue_size` keeps increasing without decreasing, there is a processing bottleneck
- If `worker_alive=False`, the worker has stopped
- If `last_error` is present, prioritize inspecting that message

## 4) Quick Health Check Commands

```bash
# Check port binding
lsof -nP -iTCP:7860 -sTCP:LISTEN

# Verify ffmpeg
ffmpeg -version | head -n 1

# Verify Python packages
python -c "import torch, gradio, soundfile; print('ok')"
```

## 5) VS Code Debug Tips

- Running in the debug console can have different permissions/environment variables than running in a terminal.
- If an issue reproduces differently, compare the terminal run vs debug run.
