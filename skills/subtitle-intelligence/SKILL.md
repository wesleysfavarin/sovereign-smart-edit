---
name: subtitle-intelligence
description: Transcribe locally and re-time subtitles after editing.
---

# Subtitle Intelligence

## Local path

Use `transcribe_local` with a local model directory and language code; use `remap_subtitles` for approved kept ranges. Review translations manually; v0.2 has no translation engine.

## Verified external path

Call `integration_status` first. If `makemyclip` is installed, `probe_integration` lists its local MCP tools, which can transcribe with whisper.cpp and burn or export captions. Use the client's connection for those tools. Never download a model implicitly, and never send subtitles to a remote service.
