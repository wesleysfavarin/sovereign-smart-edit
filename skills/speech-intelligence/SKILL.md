---
name: speech-intelligence
description: Review transcripts for fillers, repeated words and adjacent retakes.
---

# Speech Intelligence

## Local path

Use `transcribe_local` with an already downloaded local faster-whisper model, then `review_speech`. Inspect candidates in context; ask for approval before deleting speech. Never treat a filler or stutter as proof of an error.

## Verified external path

Call `integration_status` first. If `autocut` is available, `autocut_plan` can build a deterministic pause/filler/retake plan from a caller-supplied word-timings JSON. If `makemyclip` is available, `probe_integration` lists its local MCP tools; use the client's own MCP connection for transcript editing. Neither adapter installs a tool, enables an LLM pass, or uploads audio.
