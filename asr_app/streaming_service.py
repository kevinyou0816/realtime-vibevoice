import time
from typing import Any, Callable, Optional

import numpy as np
from realtime_asr import AudioBuffer

from .protocols import (
    AppendErrorCallback,
    DebugLogCallback,
    EnqueueAudioCallback,
    GetResultsCallback,
    StartWorkerCallback,
)


class StreamingInputService:
    """Handles microphone streaming audio processing and VAD-based utterance segmentation."""

    def __init__(
        self,
        audio_buffer_factory: Callable[[], AudioBuffer],
        enqueue_callback: EnqueueAudioCallback,
        start_worker_callback: StartWorkerCallback,
        get_results_callback: GetResultsCallback,
        append_error_callback: AppendErrorCallback,
        debug_log: DebugLogCallback,
    ):
        self.audio_buffer_factory = audio_buffer_factory
        self.enqueue_callback = enqueue_callback
        self.start_worker_callback = start_worker_callback
        self.get_results_callback = get_results_callback
        self.append_error_callback = append_error_callback
        self.debug_log = debug_log

        self.audio_buffer: Optional[AudioBuffer] = None
        self.last_stream_samples = 0
        self.callback_count = 0
        self.last_input_kind = "none"
        self.last_sample_rate = 0
        self.last_delta_samples = 0
        self.last_stream_error = ""
        self.recording_started_at: Optional[float] = None
        self.callbacks_since_recording_start = 0

    def _extract_audio_payload(self, audio_tuple) -> tuple[Optional[int], Optional[np.ndarray]]:
        """Converts Gradio audio payload to standard format (sr, mono float32 ndarray)."""
        if isinstance(audio_tuple, str):
            import soundfile as sf_mod

            audio_data, sr = sf_mod.read(audio_tuple, dtype="float32")
            return int(sr), np.asarray(audio_data)

        if isinstance(audio_tuple, tuple) and len(audio_tuple) == 2:
            sr, audio_data = audio_tuple
            return int(sr), np.asarray(audio_data)

        if isinstance(audio_tuple, dict):
            # Handles cases where dict payload comes in depending on Gradio version.
            if audio_tuple.get("path"):
                import soundfile as sf_mod

                audio_data, sr = sf_mod.read(audio_tuple["path"], dtype="float32")
                return int(sr), np.asarray(audio_data)

            sr = audio_tuple.get("sample_rate") or audio_tuple.get("sampling_rate")
            audio_data = audio_tuple.get("data") or audio_tuple.get("array")
            if sr is not None and audio_data is not None:
                return int(sr), np.asarray(audio_data)

        return None, None

    def reset(self):
        self.audio_buffer = self.audio_buffer_factory()
        self.last_stream_samples = 0
        self.callback_count = 0
        self.last_input_kind = "none"
        self.last_sample_rate = 0
        self.last_delta_samples = 0
        self.last_stream_error = ""
        self.recording_started_at = None
        self.callbacks_since_recording_start = 0

    def on_start_recording(self):
        self.last_stream_samples = 0
        self.recording_started_at = time.time()
        self.callbacks_since_recording_start = 0
        if self.audio_buffer is None:
            self.audio_buffer = self.audio_buffer_factory()
        else:
            self.audio_buffer.reset()
        self.debug_log("recording started: stream cursor reset")
        return self.get_results_callback()

    def flush_pending_audio(self, context_info):
        if self.audio_buffer is None:
            return self.get_results_callback()

        self.start_worker_callback()
        pending = self.audio_buffer.flush()
        if pending is not None and len(pending) > 0:
            if len(pending) / self.audio_buffer.sample_rate >= self.audio_buffer.min_speech_duration:
                self.enqueue_callback(pending, context_info)
                self.debug_log(
                    f"recording stopped: flushed pending audio samples={len(pending)}"
                )
            else:
                self.debug_log(
                    f"recording stopped: dropped short pending audio sec={len(pending)/self.audio_buffer.sample_rate:.2f}"
                )

        self.recording_started_at = None
        return self.get_results_callback()

    def process_streaming_audio(self, audio_tuple, context_info):
        self.callback_count += 1
        if self.recording_started_at is not None:
            self.callbacks_since_recording_start += 1
        self.last_input_kind = type(audio_tuple).__name__ if audio_tuple is not None else "None"
        self.start_worker_callback()

        if self.audio_buffer is None:
            self.audio_buffer = self.audio_buffer_factory()

        if audio_tuple is None:
            return self.get_results_callback()

        try:
            sr, audio_data = self._extract_audio_payload(audio_tuple)
            if sr is None or audio_data is None:
                self.last_stream_error = f"unsupported input payload: {self.last_input_kind}"
                return self.get_results_callback()

            if audio_data.size == 0:
                return self.get_results_callback()

            self.last_sample_rate = int(sr)

            if audio_data.dtype == np.int16:
                audio_data = audio_data.astype(np.float32) / 32768.0
            elif audio_data.dtype != np.float32:
                audio_data = audio_data.astype(np.float32)

            if audio_data.ndim > 1:
                audio_data = audio_data.mean(axis=1)

            total_samples = len(audio_data)
            if self.last_stream_samples > 0 and total_samples > self.last_stream_samples:
                audio_data = audio_data[self.last_stream_samples :]
            elif self.last_stream_samples > 0 and total_samples <= self.last_stream_samples:
                self.last_stream_samples = 0

            self.last_stream_samples = total_samples

            if audio_data.size == 0:
                return self.get_results_callback()

            if sr != 16000:
                new_len = int(len(audio_data) / sr * 16000)
                if new_len > 0:
                    audio_data = np.interp(
                        np.linspace(0, len(audio_data) - 1, new_len),
                        np.arange(len(audio_data)),
                        audio_data,
                    )

            self.last_delta_samples = len(audio_data)

            self.debug_log(
                f"stream chunk processed: sr={sr}, delta_samples={len(audio_data)}, buffer_sec={self.audio_buffer.duration:.2f}"
            )

            completed_audio = self.audio_buffer.add_chunk(audio_data)
            if completed_audio is not None:
                self.enqueue_callback(completed_audio, context_info)
                self.debug_log(
                    f"utterance completed: samples={len(completed_audio)}"
                )
            self.last_stream_error = ""

        except Exception as e:
            print(f"[Error] process_streaming_audio: {e}")
            self.append_error_callback(e)
            self.last_stream_error = str(e)

        return self.get_results_callback()

    @property
    def buffer_duration_sec(self) -> float:
        if self.audio_buffer is None:
            return 0.0
        return self.audio_buffer.duration

    def debug_snapshot(self) -> dict[str, Any]:
        recording_elapsed_sec = 0.0
        if self.recording_started_at is not None:
            recording_elapsed_sec = max(0.0, time.time() - self.recording_started_at)
        return {
            "callback_count": self.callback_count,
            "last_input_kind": self.last_input_kind,
            "last_sample_rate": self.last_sample_rate,
            "last_delta_samples": self.last_delta_samples,
            "last_stream_error": self.last_stream_error,
            "is_recording": self.recording_started_at is not None,
            "recording_elapsed_sec": recording_elapsed_sec,
            "callbacks_since_recording_start": self.callbacks_since_recording_start,
        }
