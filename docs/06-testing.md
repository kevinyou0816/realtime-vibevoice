# 06. Testing and Verification

## Current Testing Strategy

Given the app-centric nature of this project, we rely on smoke tests and a feature verification checklist.

## Smoke Test

```bash
python app.py --port 7860
```

Expected results:
- Server starts successfully
- UI is accessible in a browser

## Feature Verification Checklist

### Real-time Microphone

- [ ] Model loads successfully
- [ ] Text accumulates after speaking
- [ ] `🩺 Runtime Status` metrics update
- [ ] `stop_recording` flush reflects results even after short pauses

### File Upload

- [ ] Audio file upload works
- [ ] Transcription results are returned
- [ ] App does not freeze on long files

## Regression Checkpoints

- Delta handling for accumulated stream input works correctly
- Worker thread starts and remains alive
- VAD tuning does not cause excessive splitting or missing utterances

## Recommended Automation (Future)

- Add unit tests with `pytest`
  - `AudioBuffer.add_chunk` boundary conditions
  - `process_streaming_audio` input type handling
  - Metrics update functions
