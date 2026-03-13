# 07. Troubleshooting

## Symptom: No Results Displayed

Check in order:

1. Run with `--debug-asr`
2. Confirm `stream chunk processed` log appears
3. Confirm `utterance completed` log appears
4. Confirm `worker dequeued` log appears
5. Check `last_error` and console errors

Actions:
- Hit the stop recording button to force a flush
- Check microphone input level
- Re-grant microphone permissions in the browser

## Symptom: Model Load Failure

Possible causes:
- Network / Hugging Face access issue
- Out of memory
- Device mismatch

Action:

```bash
python app.py --device cpu
```

## Symptom: ffmpeg-related Errors

Action:

```bash
brew install ffmpeg
ffmpeg -version
```

## Symptom: Port Conflict

Action:

```bash
lsof -nP -iTCP:7860 -sTCP:LISTEN
python app.py --port 7866
```

## Symptom: Works in Terminal but Not in Debug Console

Actions:
- Ensure the same `.venv` interpreter is used
- Compare environment variables between terminal run and debug run
