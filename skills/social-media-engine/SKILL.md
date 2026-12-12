---
name: social-media-engine
description: Export landscape, square and vertical social versions.
---

# Social Media Engine

## Local path

Use `render_video` with aspect `16:9`, `1:1` or `9:16`. V0.2 uses fit-and-pad, not face tracking or smart crop. Review readable text and framing.

## Verified external path

Call `integration_status` first. If `makemyclip` is installed, `probe_integration` can list its local MCP tools for reframing, platform targets and export. Use the client's connection for those operations. Do not publish automatically; show the person the rendered file and let them approve the upload.
