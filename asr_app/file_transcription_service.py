import tempfile
import time

import numpy as np
import soundfile as sf
import torch
from vibevoice.processor.audio_utils import load_audio_use_ffmpeg

from .protocols import GetEngineCallback


class FileTranscriptionService:
    """Handles file-uploaded content transcription."""

    def __init__(self, get_engine: GetEngineCallback):
        self.get_engine = get_engine

    def process_file_audio(self, audio_file, context_info):
        asr_engine = self.get_engine()
        if asr_engine is None:
            return "⚠️ Model has not been loaded."
        if audio_file is None:
            return "⚠️ Please upload an audio file."

        audio_data, sr = load_audio_use_ffmpeg(audio_file, resample=False)
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        audio_int16 = (audio_data * 32768.0).clip(-32768, 32767).astype(np.int16)
        sf.write(tmp.name, audio_int16, sr, subtype="PCM_16")
        tmp.close()

        inputs = asr_engine.processor(
            audio=tmp.name,
            sampling_rate=sr,
            return_tensors="pt",
            add_generation_prompt=True,
            context_info=context_info if context_info else None,
        )
        inputs = {
            k: v.to(asr_engine.device) if isinstance(v, torch.Tensor) else v
            for k, v in inputs.items()
        }

        gen_kwargs = {
            "max_new_tokens": 32768,
            "do_sample": False,
            "pad_token_id": asr_engine.processor.pad_id,
            "eos_token_id": asr_engine.processor.tokenizer.eos_token_id,
        }

        start = time.time()
        with torch.no_grad():
            output_ids = asr_engine.model.generate(**inputs, **gen_kwargs)
        elapsed = time.time() - start

        generated_ids = output_ids[0, inputs["input_ids"].shape[1] :]
        text = asr_engine.processor.decode(generated_ids, skip_special_tokens=True)

        try:
            segments = asr_engine.processor.post_process_transcription(text)
        except Exception:
            segments = []

        output = f"📄 File transcription results (⏱ {elapsed:.1f} seconds)\n{'=' * 50}\n\n"
        if segments:
            for seg in segments:
                spk = seg.get("speaker_id", "?")
                txt = seg.get("text", "")
                st = seg.get("start_time", "")
                et = seg.get("end_time", "")
                output += f"[{st}-{et}] Speaker {spk}: {txt}\n"
        else:
            output += text

        return output
