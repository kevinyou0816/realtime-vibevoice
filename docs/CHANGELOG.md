# Changelog

All notable changes to this project will be documented in this file.

The format is based on Keep a Changelog,
and this project follows Semantic Versioning.

## [Unreleased]

No notable changes yet.

## [0.1.1] - 2026-03-07

### Added
- Development documentation suite under `docs/`.
- Runtime status panel for streaming ASR diagnostics in `app.py`.
- Debug logging mode with `--debug-asr`.
- Recording start/stop hooks for stream cursor reset and pending-audio flush.
- GitHub collaboration templates: issue and pull request templates.

### Changed
- Streaming audio processing now supports cumulative microphone payloads via delta extraction.
- VAD defaults tuned for low-volume microphone environments.

### Fixed
- Reduced cases where realtime transcript output was not shown due to utterance boundary misses.

## [0.1.0] - 2026-03-07

### Added
- Initial realtime ASR web app using VibeVoice-ASR.
- Microphone streaming transcription and file upload transcription.
