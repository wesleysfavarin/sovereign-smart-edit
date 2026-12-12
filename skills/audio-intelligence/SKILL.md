---
name: audio-intelligence
description: Normalize speech loudness and optionally reduce stationary noise.
---

# Audio Intelligence

## Local path

Use `render_video` with `normalize=true` and `denoise` only when necessary. Audition music and speech; avoid over-processing. Loudness target is -16 LUFS in a single pass.

## Verified external path

Call `integration_status` first. When `autocut` is available, `autocut_plan` exposes its deterministic plan; rendering with autocut's broadcast chain is intentionally out of scope because it would write a second video without approval. WeftCut can expose its local audio tools through `probe_integration` for a client that already has the app open. No adapter uploads audio or uses a paid service.
