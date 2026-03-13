# 01. Architecture

## Overview

The project is structured into three main layers.

1. Entry point layer: `app.py`
2. Application layer: `asr_app/*`
3. Model layer: `realtime_asr.py` + `VibeVoice/vibevoice/*`

## Component Responsibilities

- `app.py`
  - CLI argument parsing and application startup

- `asr_app/ui.py`
  - Builds Gradio UI and binds controller callbacks

- `asr_app/controller.py`
  - Manages real-time and file transcription flows
  - Oversees queue/worker thread lifecycle
  - Computes runtime status values

- `asr_app/worker_service.py`
  - Manages transcription queue/worker thread and accumulated text

- `asr_app/streaming_service.py`
  - Normalizes microphone streaming input (delta handling)
  - Resampling + VAD-based utterance segmentation
  - Handles start/stop recording hooks

- `asr_app/file_transcription_service.py`
  - Handles transcription of uploaded audio/video files

- `asr_app/metrics.py`
  - Aggregates metrics for the status panel

- `asr_app/config.py`
  - Default VAD and audio buffer settings

- `realtime_asr.py`
  - `RealtimeASR`: model/processor loading, inference, decoding
  - `AudioBuffer`: energy-based VAD to detect utterance boundaries

- `VibeVoice` module
  - `VibeVoiceASRProcessor`: input encoding, decoding, segment post-processing
  - `VibeVoiceASRForConditionalGeneration`: generation model
  - `audio_utils.load_audio_use_ffmpeg`: file-based audio loading

## Data Flow (Real-time)

1. Audio chunk received via `mic_input.stream()` callback
2. Accumulated input normalized (delta handling)
3. Resampled to 16kHz if needed
4. Utterance boundaries detected via `AudioBuffer.add_chunk()`
5. Completed utterance pushed into `_asr_queue`
6. `_asr_worker` runs `RealtimeASR.transcribe()`
7. Resulting text appended to `_accumulated_text`
8. `gr.Timer` updates the UI

## Concurrency Model

- UI callback thread: lightweight input cleanup + queue enqueue
- Worker thread (single): dedicated to model inference
- Shared data (`_accumulated_text`, metrics) protected by locks

## Runtime Status Panel Metrics

- `worker_alive`
- `queue_size`
- `buffer_sec`
- `processed_count`
- `last_utterance_sec`
- `last_latency_sec`
- `avg_latency_sec`
- `transcript_chars`
- `last_error` (when an error occurs)

## Key Design Points

- UI non-blocking: heavy inference occurs in the worker thread
- Delta handling for accumulated audio input via `_last_stream_samples`
- Flush remaining buffer on recording stop (`stop_recording`)
- Sensitive VAD defaults to handle low-volume environments
