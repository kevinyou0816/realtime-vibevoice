import queue as _queue
import threading
import time
from typing import Optional

import numpy as np

from .protocols import DebugLogCallback, GetEngineCallback, RuntimeMetricsProtocol


class ASRWorkerService:
    """Manages background transcription queue/worker and accumulated text."""

    def __init__(self, metrics: RuntimeMetricsProtocol, debug_log: DebugLogCallback):
        self.metrics = metrics
        self.debug_log = debug_log

        self.asr_queue: _queue.Queue = _queue.Queue()
        self.result_lock = threading.Lock()
        self.accumulated_text = ""
        self.worker_thread: Optional[threading.Thread] = None

    def _run_worker(self, get_engine: GetEngineCallback):
        while True:
            item = self.asr_queue.get()
            if item is None:
                self.debug_log("worker received shutdown signal")
                break

            completed_audio, context_info = item
            worker_start = time.time()
            utterance_sec = len(completed_audio) / 16000 if len(completed_audio) > 0 else 0.0
            self.debug_log(
                f"worker dequeued utterance: samples={len(completed_audio)}, sec={utterance_sec:.2f}"
            )

            try:
                asr_engine = get_engine()
                if asr_engine is None:
                    raise RuntimeError("ASR engine is not loaded")

                result = asr_engine.transcribe(
                    audio=completed_audio,
                    sample_rate=16000,
                    context_info=context_info or None,
                    max_new_tokens=4096,
                    stream=False,
                )
                segments = result["segments"]
                raw = result["raw_text"].strip()
                elapsed = result["generation_time"]

                line = ""
                if segments:
                    for seg in segments:
                        line += seg.get("text", "") + "\n"
                elif raw:
                    line = raw + "\n"

                print(f"[Recognition {elapsed:.1f}s] {line.strip()}")
                with self.result_lock:
                    self.accumulated_text += line

                wall_latency = time.time() - worker_start
                self.metrics.update_success(utterance_sec=utterance_sec, latency_sec=wall_latency)
                self.debug_log(
                    f"worker transcription done: elapsed={elapsed:.2f}s, wall={wall_latency:.2f}s, text_len={len(line.strip())}"
                )
            except Exception as e:
                print(f"[Error] Transcription failed: {e}")
                with self.result_lock:
                    self.accumulated_text += f"❌ Transcription error: {e}\n"
                self.metrics.update_error(str(e))
            finally:
                self.asr_queue.task_done()

    def start_worker(self, get_engine: GetEngineCallback):
        if self.worker_thread is None or not self.worker_thread.is_alive():
            self.worker_thread = threading.Thread(target=self._run_worker, args=(get_engine,), daemon=True)
            self.worker_thread.start()
            self.debug_log("worker thread started")

    def enqueue(self, audio: np.ndarray, context_info: Optional[str]):
        self.asr_queue.put((audio, context_info))

    def queue_size(self) -> int:
        return self.asr_queue.qsize()

    def reset_results(self):
        with self.result_lock:
            self.accumulated_text = ""

    def poll_results(self) -> str:
        with self.result_lock:
            return self.accumulated_text

    def append_processing_error(self, err: Exception):
        with self.result_lock:
            self.accumulated_text += f"❌ Audio processing error: {err}\n"

    def is_worker_alive(self) -> bool:
        return self.worker_thread is not None and self.worker_thread.is_alive()
