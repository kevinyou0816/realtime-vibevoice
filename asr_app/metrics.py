import threading


class RuntimeMetrics:
    """런타임 상태 패널용 메트릭을 관리합니다."""

    def __init__(self):
        self._lock = threading.Lock()
        self._processed_count = 0
        self._last_latency_sec = 0.0
        self._avg_latency_sec = 0.0
        self._last_utterance_sec = 0.0
        self._last_error = ""

    def reset(self):
        with self._lock:
            self._processed_count = 0
            self._last_latency_sec = 0.0
            self._avg_latency_sec = 0.0
            self._last_utterance_sec = 0.0
            self._last_error = ""

    def update_success(self, utterance_sec: float, latency_sec: float):
        with self._lock:
            self._processed_count += 1
            self._last_utterance_sec = utterance_sec
            self._last_latency_sec = latency_sec
            self._avg_latency_sec += (latency_sec - self._avg_latency_sec) / self._processed_count
            self._last_error = ""

    def update_error(self, err: str):
        with self._lock:
            self._last_error = err

    def snapshot(self):
        with self._lock:
            return {
                "processed_count": self._processed_count,
                "last_latency_sec": self._last_latency_sec,
                "avg_latency_sec": self._avg_latency_sec,
                "last_utterance_sec": self._last_utterance_sec,
                "last_error": self._last_error,
            }
