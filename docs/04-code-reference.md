# 04. Code Reference

## File Responsibilities

### `app.py`

- Entry point
- CLI parsing and assembling `RealtimeASRController` + `RealtimeASRUI`

### `asr_app/controller.py`

- `RealtimeASRController`
- Orchestrates UI requests
- Composes service objects

### `asr_app/streaming_service.py`

- `StreamingInputService`
- Delta handling for microphone stream, resampling, VAD segmentation
- Handles recording start/stop hooks

### `asr_app/worker_service.py`

- `ASRWorkerService`
- Queue enqueue/consume, background transcription, accumulated result management

### `asr_app/file_transcription_service.py`

- `FileTranscriptionService`
- Handles transcription from uploaded files

### `asr_app/ui.py`

- `RealtimeASRUI`
- Creates Gradio components
- Binds controller callbacks

### `asr_app/metrics.py`

- `RuntimeMetrics`
- Aggregates throughput/latency/error state

### `asr_app/config.py`

- `DEFAULT_AUDIO_BUFFER_CONFIG`

### `realtime_asr.py`

- `RealtimeASR`
  - Auto device selection
  - Processor/model loading
  - `transcribe()` -> `generate()` -> decode

- `AudioBuffer`
  - Chunk accumulation
  - RMS-based silence detection
  - Returns utterance-level audio

## Key Functions Summary

- `process_streaming_audio(audio_tuple, context_info)`
  - Normalizes accumulated audio input using delta handling
  - Converts to mono + resamples
  - Enqueues when VAD completes

- `_asr_worker()`
  - Consumes queue
  - Calls `asr_engine.transcribe()`
  - Accumulates results and updates metrics

- `flush_pending_audio(context_info)`
  - Forces enqueuing of remaining buffer at recording end

## Configuration Values

- `AUDIO_BUFFER_CONFIG` (app-level VAD tuning)
  - `sample_rate=16000`
  - `silence_threshold=0.005`
  - `silence_duration=0.8`
  - `min_speech_duration=0.3`
  - `max_buffer_duration=30.0`

## Extension Points

- Increase number of workers (currently single worker)
- Per-session state separation (currently global state)
- Metrics backend integration (currently a UI text panel)
