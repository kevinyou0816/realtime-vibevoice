#!/usr/bin/env python
"""VibeVoice-ASR Gradio app entry point."""

import argparse

from asr_app.controller import RealtimeASRController
from asr_app.ui import RealtimeASRUI


def parse_args():
    parser = argparse.ArgumentParser(description="VibeVoice-ASR real-time speech recognition")
    parser.add_argument(
        "--model_path",
        default="microsoft/VibeVoice-ASR",
        help="HuggingFace model ID or local path",
    )
    parser.add_argument(
        "--device",
        default="auto",
        choices=["auto", "cuda", "mps", "cpu"],
    )
    parser.add_argument("--port", type=int, default=7860)
    parser.add_argument("--share", action="store_true", help="Generate Gradio share link")
    parser.add_argument(
        "--autoload", action="store_true", help="Automatically load model on startup"
    )
    parser.add_argument(
        "--debug-asr",
        action="store_true",
        help="Output real-time ASR debug logs",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    controller = RealtimeASRController(debug_asr=args.debug_asr)
    if args.debug_asr:
        print("[DEBUG_ASR] debug mode enabled")

    if args.autoload:
        controller.load_model(args.model_path, args.device)

    demo = RealtimeASRUI(controller).build()
    demo.launch(
        server_port=args.port,
        share=args.share,
    )


if __name__ == "__main__":
    main()
