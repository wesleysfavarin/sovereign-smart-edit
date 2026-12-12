# Validation

Local engine tests: `python -m unittest discover -s tests -v`. Synthetic source has real encoded video and audio including a silent interval; test checks detected silence, 720p MP4 output, vertical format, appended outro and duration. Other checks cover range merging, invalid ranges, path traversal, symlinks, overwrite protection, transcript flagging and subtitle remapping.

The built-in MCP stdio fallback was tested by launching a subprocess, negotiating protocol 2025-06-18, listing seven tools, calling doctor and rejecting invalid arguments. The official SDK could not be installed in this environment.

Not yet validated: Whisper inference with a real locally installed model, MCP handshake in target apps, macOS-specific runtime, long recordings, perceptual quality, plugin submission. These are release gates for wider distribution, not claims of completed functionality.
