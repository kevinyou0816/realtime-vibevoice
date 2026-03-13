from typing import Any, Callable, Optional, Protocol

import numpy as np


class ASREngineProtocol(Protocol):
    device: Any
    processor: Any
    model: Any

    def transcribe(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        context_info: Optional[str] = None,
        max_new_tokens: int = 4096,
        stream: bool = False,
    ) -> dict: ...


class RuntimeMetricsProtocol(Protocol):
    def reset(self) -> None: ...

    def update_success(self, utterance_sec: float, latency_sec: float) -> None: ...

    def update_error(self, err: str) -> None: ...

    def snapshot(self) -> dict: ...


class UIControllerProtocol(Protocol):
    def load_model(self, model_path: str, device: str) -> str: ...

    def poll_results(self) -> str: ...

    def poll_runtime_status(self) -> str: ...

    def poll_runtime_status_table(self): ...

    def poll_mic_warning(self) -> str: ...

    def process_streaming_audio(self, audio_tuple, context_info): ...

    def on_start_recording(self): ...

    def flush_pending_audio(self, context_info): ...

    def reset_session(self) -> str: ...

    def process_file_audio(self, audio_file, context_info): ...


DebugLogCallback = Callable[[str], None]
GetResultsCallback = Callable[[], str]
StartWorkerCallback = Callable[[], None]
AppendErrorCallback = Callable[[Exception], None]
EnqueueAudioCallback = Callable[[np.ndarray, Optional[str]], None]
GetEngineCallback = Callable[[], Optional[ASREngineProtocol]]