---
name: export-quality
description: Render MP4, inspect metadata and hand off an edit decision list.
---

# Export Quality

## Local path

Use `render_video` and `inspect_video` to confirm video, audio, duration and dimensions. Play back cuts and check A/V synchronization and readability; metadata alone is not perceptual QC.

## Verified external path

Call `integration_status` first. `silencecutter_plan` writes a new FCPXML for Final Cut Pro; `autocut_plan` returns a deterministic cut plan. `probe_integration` lists the local MCP tools of an installed `makemyclip` or `weftcut` server. Confirm output paths, hashes and remote refs before publishing. Never overwrite the source or force-push an upstream mirror.
