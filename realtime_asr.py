"""
VibeVoice-ASR real-time speech recognition engine

Receives microphone input, finds speech segments using VAD (Voice Activity Detection),
and performs real-time text conversion with VibeVoice-ASR model.
"""

import time
import threading
import queue
import numpy as np
import torch
import soundfile as sf
import tempfile
from typing import Optional, Generator
from transformers import TextIteratorStreamer

from vibevoice.modular.modeling_vibevoice_asr import VibeVoiceASRForConditionalGeneration
from vibevoice.processor.vibevoice_asr_processor import VibeVoiceASRProcessor


class RealtimeASR:
    """VibeVoice-ASR real-time speech recognition engine."""

    SAMPLE_RATE = 16000  # VibeVoice internally resamples, but 16kHz input is recommended

    def __init__(
        self,
        model_path: str = "microsoft/VibeVoice-ASR",
        device: str = "auto",
        dtype: Optional[torch.dtype] = None,
        attn_implementation: str = "auto",
    ):
        if device == "auto":
            if torch.cuda.is_available():
                device = "cuda"
            elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                device = "mps"
            else:
                device = "cpu"

        if dtype is None:
            dtype = torch.float32 if device == "cpu" else torch.bfloat16

        if attn_implementation == "auto":
            if device == "cuda":
                try:
                    import flash_attn  # noqa: F401
                    attn_implementation = "flash_attention_2"
                except ImportError:
                    attn_implementation = "sdpa"
            else:
                attn_implementation = "sdpa"

        print(f"[RealtimeASR] Loading model... ({model_path})")
        print(f"  device={device}, dtype={dtype}, attn={attn_implementation}")

        self.processor = VibeVoiceASRProcessor.from_pretrained(model_path)
        self.model = VibeVoiceASRForConditionalGeneration.from_pretrained(
            model_path,
            dtype=dtype,
            attn_implementation=attn_implementation,
            trust_remote_code=True,
        )
        self.model = self.model.to(device)
        self.model.eval()
        self.device = device
        self.dtype = dtype
        print("[RealtimeASR] Model loading completed ✅")

    def transcribe(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        context_info: Optional[str] = None,
        max_new_tokens: int = 4096,
        stream: bool = False,
    ):
        """
        Converts audio array to text.

        Args:
            audio: float32 numpy array (-1.0 ~ 1.0)
            sample_rate: audio sample rate
            context_info: hotword/context (e.g., "VibeVoice,Microsoft")
            max_new_tokens: maximum number of generated tokens
            stream: if True, returns Generator[str] (streaming output)

        Returns:
            stream=False: dict with raw_text, segments, generation_time
            stream=True: Generator[str] yielding partial text
        """
        # Save as temporary wav file (processor expects file path)
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        audio_int16 = (audio * 32768.0).clip(-32768, 32767).astype(np.int16)
        sf.write(tmp.name, audio_int16, sample_rate, subtype="PCM_16")
        tmp.close()

        inputs = self.processor(
            audio=tmp.name,
            sampling_rate=sample_rate,
            return_tensors="pt",
            add_generation_prompt=True,
            context_info=context_info,
        )
        inputs = {
            k: v.to(self.device) if isinstance(v, torch.Tensor) else v
            for k, v in inputs.items()
        }

        gen_kwargs = {
            "max_new_tokens": max_new_tokens,
            "do_sample": False,
            "pad_token_id": self.processor.pad_id,
            "eos_token_id": self.processor.tokenizer.eos_token_id,
        }

        if stream:
            return self._stream_generate(inputs, gen_kwargs)
        else:
            return self._batch_generate(inputs, gen_kwargs)

    def _batch_generate(self, inputs: dict, gen_kwargs: dict) -> dict:
        start = time.time()
        with torch.no_grad():
            output_ids = self.model.generate(**inputs, **gen_kwargs)
        elapsed = time.time() - start

        generated_ids = output_ids[0, inputs["input_ids"].shape[1]:]
        text = self.processor.decode(generated_ids, skip_special_tokens=True)

        try:
            segments = self.processor.post_process_transcription(text)
        except Exception:
            segments = []

        return {"raw_text": text, "segments": segments, "generation_time": elapsed}

    def _stream_generate(self, inputs: dict, gen_kwargs: dict) -> Generator[str, None, None]:
        streamer = TextIteratorStreamer(
            self.processor.tokenizer, skip_prompt=True, skip_special_tokens=True
        )
        gen_kwargs["streamer"] = streamer

        thread = threading.Thread(
            target=self._generate_in_thread, args=(inputs, gen_kwargs)
        )
        thread.start()

        for token_text in streamer:
            yield token_text

        thread.join()

    def _generate_in_thread(self, inputs: dict, gen_kwargs: dict):
        with torch.no_grad():
            self.model.generate(**inputs, **gen_kwargs)


class AudioBuffer:
    """
    Buffers microphone audio and detects speech end using VAD (energy-based).
    """

    def __init__(
        self,
        sample_rate: int = 16000,
        silence_threshold: float = 0.01,
        silence_duration: float = 1.5,
        min_speech_duration: float = 0.5,
        max_buffer_duration: float = 60.0,
    ):
        self.sample_rate = sample_rate
        self.silence_threshold = silence_threshold
        self.silence_duration = silence_duration
        self.min_speech_duration = min_speech_duration
        self.max_buffer_duration = max_buffer_duration

        self._buffer: list[np.ndarray] = []
        self._total_samples = 0
        self._silence_samples = 0
        self._has_speech = False

    def add_chunk(self, chunk: np.ndarray) -> Optional[np.ndarray]:
        """
        Adds an audio chunk.

        Returns:
            If speech has ended, the entire audio array, otherwise None
        """
        self._buffer.append(chunk)
        self._total_samples += len(chunk)

        rms = np.sqrt(np.mean(chunk ** 2))

        if rms < self.silence_threshold:
            self._silence_samples += len(chunk)
        else:
            self._silence_samples = 0
            self._has_speech = True

        silence_sec = self._silence_samples / self.sample_rate
        total_sec = self._total_samples / self.sample_rate

        # If sufficient silence is detected after speech, or max buffer length reached
        if (self._has_speech and silence_sec >= self.silence_duration) or (
            total_sec >= self.max_buffer_duration
        ):
            audio = self.flush()
            if audio is not None and len(audio) / self.sample_rate >= self.min_speech_duration:
                return audio
            self.reset()
        return None

    def flush(self) -> Optional[np.ndarray]:
        """Returns the current buffer's audio and resets."""
        if not self._buffer:
            return None
        audio = np.concatenate(self._buffer)
        self.reset()
        return audio

    def reset(self):
        self._buffer.clear()
        self._total_samples = 0
        self._silence_samples = 0
        self._has_speech = False

    @property
    def duration(self) -> float:
        return self._total_samples / self.sample_rate
