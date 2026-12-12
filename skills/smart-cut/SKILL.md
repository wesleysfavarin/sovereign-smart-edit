---
name: smart-cut
description: Plan non-destructive video cuts and remove approved pauses.
---

# Smart Cut

## Local path

Call `inspect_video` then `plan_cuts`. Check deliberate pauses, music, screen demonstrations and protected ranges. Render only approved kept intervals; never overwrite original files.

## Verified external path

Call `integration_status` first. When available:

- `autocut_plan` returns a deterministic `--dry-run` plan with keep/removed intervals and reasons. It never renders or calls an LLM.
- `silencecutter_plan` writes a new FCPXML from `cutcli` without opening Final Cut or downloading a speech model.
- For `makemyclip`, use `probe_integration` to confirm the local MCP tool list, then let the client call its timeline tools.

Compare the external plan with `plan_cuts`; they may disagree on music, breaths and demonstrations. Present original-time intervals and ask before rendering.
