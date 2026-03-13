import gradio as gr

from .protocols import UIControllerProtocol


class RealtimeASRUI:
    """Creates Gradio UI and connects controller callbacks."""

    def __init__(self, controller: UIControllerProtocol):
        self.controller = controller

    def build(self):
        with gr.Blocks(title="VibeVoice-ASR Real-time Speech Recognition") as demo:
            gr.Markdown(
                """
                # 🎙️ VibeVoice-ASR Real-time Speech Recognition
                Real-time speech-to-text conversion demo using Microsoft VibeVoice-ASR
                """
            )

            with gr.Accordion("⚙️ Model Settings", open=True):
                with gr.Row():
                    model_path_input = gr.Textbox(
                        value="microsoft/VibeVoice-ASR",
                        label="Model Path",
                        info="HuggingFace model ID or local path",
                    )
                    device_input = gr.Dropdown(
                        choices=["auto", "cuda", "mps", "cpu"],
                        value="auto",
                        label="Device",
                    )
                    load_btn = gr.Button("📥 Load Model", variant="primary")
                model_status = gr.Textbox(label="Status", interactive=False)
                load_btn.click(self.controller.load_model, [model_path_input, device_input], model_status)

            with gr.Tab("🎤 Real-time Microphone"):
                gr.Markdown(
                    "Press the microphone button to start real-time speech recognition. If input doesn't work, allow microphone permissions in the browser address bar, and try opening in Chrome/Safari instead of the VS Code built-in browser."
                )

                with gr.Row():
                    context_input = gr.Textbox(
                        label="Hotword/Context (optional)",
                        placeholder="e.g., VibeVoice,Microsoft,GPT",
                        info="Comma-separated keywords to improve recognition accuracy",
                    )

                mic_input = gr.Audio(
                    sources=["microphone"],
                    type="numpy",
                    streaming=True,
                    label="Microphone Input",
                )

                transcript_output = gr.Textbox(
                    label="📝 Recognition Results",
                    lines=14,
                    max_lines=14,
                    autoscroll=True,
                    interactive=False,
                )

                runtime_status_output = gr.Dataframe(
                    label="🩺 Runtime Status",
                    headers=["Item", "Value", "Item", "Value", "Item", "Value", "Item", "Value"],
                    datatype=["str", "str", "str", "str", "str", "str", "str", "str"],
                    row_count=(13, "dynamic"),
                    interactive=False,
                )

                mic_warning_output = gr.Textbox(
                    label="🚨 Microphone Input Check",
                    lines=2,
                    interactive=False,
                )

                result_timer = gr.Timer(value=0.3, active=True)
                result_timer.tick(self.controller.poll_results, outputs=[transcript_output])
                result_timer.tick(self.controller.poll_runtime_status_table, outputs=[runtime_status_output])
                result_timer.tick(self.controller.poll_mic_warning, outputs=[mic_warning_output])

                with gr.Row():
                    reset_btn = gr.Button("🗑️ Reset", variant="secondary")

                mic_input.stream(
                    self.controller.process_streaming_audio,
                    inputs=[mic_input, context_input],
                    outputs=[transcript_output],
                    stream_every=0.2,
                    concurrency_limit=None,
                )
                mic_input.start_recording(
                    self.controller.on_start_recording,
                    outputs=[transcript_output],
                )
                mic_input.stop_recording(
                    self.controller.flush_pending_audio,
                    inputs=[context_input],
                    outputs=[transcript_output],
                )
                reset_btn.click(self.controller.reset_session, outputs=[transcript_output])

            with gr.Tab("📁 File Upload"):
                gr.Markdown("Upload audio/video files for transcription. (Max 60 minutes)")

                file_input = gr.Audio(
                    sources=["upload"],
                    type="filepath",
                    label="Audio File",
                )
                file_context = gr.Textbox(
                    label="Hotword/Context (optional)",
                    placeholder="e.g., VibeVoice,Microsoft",
                )
                file_btn = gr.Button("▶️ Start Transcription", variant="primary")
                file_output = gr.Textbox(
                    label="📝 Transcription Results",
                    lines=20,
                    max_lines=50,
                    interactive=False,
                )
                file_btn.click(self.controller.process_file_audio, [file_input, file_context], file_output)

        return demo
