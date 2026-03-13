# VibeVoice-ASR Real-time Speech Recognition

This is a **real-time speech-to-text** conversion application using the Microsoft [VibeVoice-ASR](https://github.com/microsoft/VibeVoice) model.

## Key Features

- **🎤 Real-time Microphone Input** — Automatically detects speech segments from microphone input and converts to text
- **📁 File Upload** — Upload audio/video files for transcription (up to 60 minutes)
- **👤 Speaker Separation** — Outputs structured results showing who (Who), when (When), and what (What) was said
- **🔤 Hotword Support** — Specify domain terms/proper nouns as hotwords to improve recognition accuracy
- **🌍 50+ Language Support** — Multi-language recognition including Korean, English, Chinese, Japanese, etc.

## Requirements

- Python 3.9+
- GPU (CUDA or Apple Silicon MPS recommended, 16GB+ VRAM recommended for 7B model)
- ffmpeg

## Installation

### 1. Install VibeVoice Package

```bash
git clone https://github.com/microsoft/VibeVoice.git
cd VibeVoice
pip install -e .
cd ..
```

### 2. Install This Project Dependencies

```bash
cd vibevoice-code
pip install -r requirements.txt
```

### 3. Install ffmpeg (macOS)

```bash
brew install ffmpeg
```

## Running

### Basic Run (Load model from web UI)

```bash
python app.py
```

### Auto-load model + Generate share link

```bash
python app.py --autoload --share
```

### Options

| Option | Description | Default |
|--------|-------------|---------|
| `--model_path` | HuggingFace model ID or local path | `microsoft/VibeVoice-ASR` |
| `--device` | Device (auto/cuda/mps/cpu) | `auto` |
| `--port` | Web server port | `7860` |
| `--share` | Generate Gradio share link | - |
| `--autoload` | Auto-load model on startup | - |

## Usage

1. Access `http://localhost:7860` in browser
2. Click "📥 Load Model" in **⚙️ Model Settings** (first run may take time for model download)
3. In **🎤 Real-time Microphone** tab, click microphone button and speak
4. When you stop speaking (1.5s silence), text conversion results are automatically displayed

### Using Hotwords

If there are terms you want to improve recognition accuracy for, enter them comma-separated in the "Hotword/Context" input field.

```
Example: VibeVoice,Microsoft,GPT-4,Transformer
```

## File Structure

```
vibevoice-code/
├── app.py              # Gradio web UI (main entry point)
├── realtime_asr.py     # Real-time ASR engine (model wrapper + audio buffer)
├── requirements.txt    # Python dependencies
└── README.md           # This file
```

## Program Architecture

This project consists of 3 main layers.

1. **Presentation Layer (`app.py`)**
- Gradio web UI composition
- Handle model load/reset/real-time streaming/file transcription events
- Use timer polling to periodically reflect accumulated transcription results on screen

2. **Application Layer (`realtime_asr.py`)**
- `RealtimeASR`: Load model/processor, inference (`generate`), decoding/post-processing
- `AudioBuffer`: Detect speech end points using energy-based VAD
- Asynchronous transcription processing with background queue/worker threads

3. **Model/Infrastructure Layer (`VibeVoice/`)**
- `VibeVoiceASRProcessor`: Input encoding, text decoding, segment post-processing
- `VibeVoiceASRForConditionalGeneration`: Actual ASR generation model
- `audio_utils.load_audio_use_ffmpeg`: File-based audio decoding

### Component Diagram

```mermaid
flowchart LR
		U[User Browser] --> G[Gradio UI app.py]

		subgraph APP[Application Layer]
			G --> L[load_model]
			G --> S[process_streaming_audio]
			G --> F[process_file_audio]
			G --> T[poll_results Timer]
			S --> B[AudioBuffer VAD]
			B -->|utterance complete| Q[_asr_queue]
			Q --> W[_asr_worker Thread]
			W --> R[RealtimeASR.transcribe]
			R --> A[_accumulated_text]
			T --> A
		end

		subgraph CORE[Model Layer]
			R --> P[VibeVoiceASRProcessor]
			R --> M[VibeVoiceASRForConditionalGeneration]
			F --> AU[load_audio_use_ffmpeg]
			P --> PP[post_process_transcription]
		end

		HF[(HF or local model)] --> P
		HF --> M
```

### Real-time Transcription Sequence

```mermaid
sequenceDiagram
		participant Mic as Gradio Mic
		participant UI as app.py callback
		participant Buf as AudioBuffer
		participant Q as _asr_queue
		participant W as _asr_worker
		participant ASR as RealtimeASR
		participant Model as VibeVoice Model

		Mic->>UI: audio chunk(stream_every=0.2)
		UI->>Buf: add_chunk(chunk)
		Buf-->>UI: None or completed_audio
		UI->>Q: put(completed_audio, context)
		W->>Q: get()
		W->>ASR: transcribe(audio)
		ASR->>Model: processor + generate + decode
		Model-->>ASR: raw_text and segments
		ASR-->>W: transcription result
		W->>UI: append to _accumulated_text
		UI-->>Mic: Display results via Timer polling
```

### Key Design Points

- **UI Non-blocking**: Streaming callbacks only enqueue, heavy inference done in worker threads
- **Utterance-based Processing**: `AudioBuffer` detects silence periods and requests transcription per sentence
- **Multi-input Support**: Handle microphone streaming and file uploads with same model engine
- **Auto Device Selection**: When `auto`, selects `cuda > mps > cpu` in order

## Notes

- VibeVoice-ASR is a 7B parameter model, minimum 16GB VRAM GPU recommended.
- On Apple Silicon Macs, uses MPS backend (16GB+ memory recommended).
- Real-time recognition uses energy-based VAD to detect speech end. Performs best in quiet environments.

## Development Documentation

- Documentation index: `docs/README.md`
- Contribution guide: `CONTRIBUTING.md`

## References

- [VibeVoice-ASR](https://github.com/microsoft/VibeVoice) - The underlying ASR model used in this application
