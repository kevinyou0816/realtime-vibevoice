from typing import Optional

from realtime_asr import AudioBuffer, RealtimeASR

from .config import DEFAULT_AUDIO_BUFFER_CONFIG
from .file_transcription_service import FileTranscriptionService
from .metrics import RuntimeMetrics
from .protocols import ASREngineProtocol
from .streaming_service import StreamingInputService
from .worker_service import ASRWorkerService


class RealtimeASRController:
    """App orchestration layer called from UI."""

    MIC_WAITING_HINT_SEC = 2.0
    MIC_NO_CALLBACK_WARN_SEC = 5.0
    MIC_ZERO_SAMPLE_WARN_SEC = 4.0

    def __init__(self, debug_asr: bool = False, audio_buffer_config: Optional[dict] = None):
        self.debug_asr = debug_asr
        self.audio_buffer_config = audio_buffer_config or DEFAULT_AUDIO_BUFFER_CONFIG
        self.asr_engine: Optional[ASREngineProtocol] = None

        self.metrics = RuntimeMetrics()
        self.worker_service = ASRWorkerService(metrics=self.metrics, debug_log=self._debug_log)
        self.streaming_service = StreamingInputService(
            audio_buffer_factory=self._new_audio_buffer,
            enqueue_callback=self.worker_service.enqueue,
            start_worker_callback=self._ensure_worker,
            get_results_callback=self.worker_service.poll_results,
            append_error_callback=self.worker_service.append_processing_error,
            debug_log=self._debug_log,
        )
        self.file_service = FileTranscriptionService(get_engine=lambda: self.asr_engine)

    def _debug_log(self, message: str):
        if self.debug_asr:
            print(f"[DEBUG_ASR] {message}")

    def _new_audio_buffer(self) -> AudioBuffer:
        return AudioBuffer(**self.audio_buffer_config)

    def _ensure_worker(self):
        self.worker_service.start_worker(get_engine=lambda: self.asr_engine)

    def load_model(self, model_path: str, device: str):
        try:
            self._debug_log(f"loading model: path={model_path}, device={device}")
            self.asr_engine = RealtimeASR(model_path=model_path, device=device)
            self._debug_log("model loaded successfully")
            return "✅ Model loaded successfully!"
        except Exception as e:
            return f"❌ Model loading failed: {e}"

    def reset_session(self):
        self.streaming_service.reset()
        self.metrics.reset()
        self.worker_service.reset_results()
        self._debug_log("session reset: audio buffer and stream cursor reset")
        return ""

    def poll_results(self):
        return self.worker_service.poll_results()

    def poll_runtime_status(self):
        items = self._runtime_status_items()
        return "\n".join(f"{k}: {v}" for k, v in items)

    def poll_runtime_status_table(self):
        """Returns runtime status in 8-column table format (item/value x 4 pairs)."""
        items = self._runtime_status_items()
        rows = []
        pair_per_row = 4
        for i in range(0, len(items), pair_per_row):
            chunk = items[i : i + pair_per_row]
            row = []
            for k, v in chunk:
                row.extend([k, v])
            while len(row) < 8:
                row.extend(["", ""])
            rows.append(row)
        return rows

    def _runtime_status_items(self):
        snapshot = self.metrics.snapshot()
        stream_snapshot = self.streaming_service.debug_snapshot()
        asr_loaded = self.asr_engine is not None
        items = [
            ("asr_loaded", str(asr_loaded)),
            ("worker_alive", str(self.worker_service.is_worker_alive())),
            ("queue_size", str(self.worker_service.queue_size())),
            ("buffer_sec", f"{self.streaming_service.buffer_duration_sec:.2f}"),
            ("stream_callbacks", str(stream_snapshot["callback_count"])),
            ("last_input_kind", str(stream_snapshot["last_input_kind"])),
            ("last_input_sr", str(stream_snapshot["last_sample_rate"])),
            ("last_delta_samples", str(stream_snapshot["last_delta_samples"])),
            ("processed_count", str(snapshot["processed_count"])),
            ("last_utterance_sec", f"{snapshot['last_utterance_sec']:.2f}"),
            ("last_latency_sec", f"{snapshot['last_latency_sec']:.2f}"),
            ("avg_latency_sec", f"{snapshot['avg_latency_sec']:.2f}"),
            ("transcript_chars", str(len(self.worker_service.poll_results()))),
        ]
        if stream_snapshot["last_stream_error"]:
            items.append(("stream_error", str(stream_snapshot["last_stream_error"])))
        if snapshot["last_error"]:
            items.append(("last_error", str(snapshot["last_error"])))
        if not asr_loaded:
            items.append(("hint", "Model has not been loaded. Please load it first in model settings."))
        elif stream_snapshot["callback_count"] == 0:
            items.append(("hint", "Microphone callbacks are not coming in. Check browser microphone permissions or browser compatibility."))
        elif stream_snapshot["last_delta_samples"] == 0:
            items.append(("hint", "Callbacks are coming in but audio samples are 0. Test with another input device/browser."))
        return items

    def poll_mic_warning(self) -> str:
        """Returns user warning message when microphone input is abnormal."""
        if self.asr_engine is None:
            return "⚠️ Model has not been loaded yet."

        stream_snapshot = self.streaming_service.debug_snapshot()
        if not stream_snapshot["is_recording"]:
            return ""

        if stream_snapshot["last_stream_error"]:
            return f"⚠️ Streaming processing error: {stream_snapshot['last_stream_error']}"

        elapsed = stream_snapshot["recording_elapsed_sec"]

        if elapsed < self.MIC_WAITING_HINT_SEC:
            return "🎤 Waiting for microphone input..."

        if (
            stream_snapshot["callbacks_since_recording_start"] == 0
            and elapsed >= self.MIC_NO_CALLBACK_WARN_SEC
        ):
            return "⚠️ No microphone callbacks. Allow browser permissions and try again with Chrome/Safari."

        if (
            stream_snapshot["last_delta_samples"] == 0
            and elapsed >= self.MIC_ZERO_SAMPLE_WARN_SEC
        ):
            return "⚠️ Audio samples are 0. Check input device/volume/browser."

        return "✅ Detecting microphone input"

    def on_start_recording(self):
        return self.streaming_service.on_start_recording()

    def flush_pending_audio(self, context_info):
        if self.asr_engine is None:
            return self.worker_service.poll_results()
        return self.streaming_service.flush_pending_audio(context_info)

    def process_streaming_audio(self, audio_tuple, context_info):
        if self.asr_engine is None:
            return self.worker_service.poll_results() + "\n⚠️ Model has not been loaded. Please load the model first."
        return self.streaming_service.process_streaming_audio(audio_tuple, context_info)

    def process_file_audio(self, audio_file, context_info):
        return self.file_service.process_file_audio(audio_file, context_info)
