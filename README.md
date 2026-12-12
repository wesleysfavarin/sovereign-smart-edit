# SOVEREIGN Smart Edit

**Offline-first video editing for AI agents.** | Edição audiovisual local, gratuita e não destrutiva.

Independent prototype v0.2.0 by Wesley S. Favarin. MIT integration code. No changes to SOVEREIGN Web One or its pending review. No mandatory paid API, account or watermark. Local processing needs FFmpeg and, optionally, a local speech model. Agent usage may still consume the agent provider's plan credits.

## Quick start / Instalação no Mac

```bash
brew install ffmpeg python@3.12
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[mcp,speech,overlay]'
export SMARTEDIT_WORKSPACE="$HOME/SmartEditWorkspace"
mkdir -p "$SMARTEDIT_WORKSPACE/brand"
smartedit doctor
```

Copy your video as `video.mov` into that workspace. For the channel preset, extract the previously downloaded AI com o Pai kit separately and copy `01_encerramento_original.mp4` into `brand/`. Private footage, avatar and outro are deliberately not distributed in this repository.

```bash
smartedit inspect video.mov
smartedit plan video.mov --min-silence 0.8
# Optional, with a previously downloaded CTranslate2 Whisper model:
smartedit transcribe video.mov video.srt --model-dir /absolute/path/to/local/model
smartedit plan video.mov --subtitle video.srt
# Example intervals ONLY: replace them with the approved intervals from your own video.
smartedit render video.mov edited.mp4 --keep-json '[[0,8],[10,20]]' \
  --title 'Novidade: SOVEREIGN Smart Edit' \
  --github 'Contribua | Deixe sua estrela no GitHub' --github-at 12 \
  --outro brand/01_encerramento_original.mp4
smartedit subtitles video.srt edited.srt --keep-json '[[0,8],[10,20]]'
smartedit inspect edited.mp4
```

Without a model, silence analysis, manual interval cuts, audio treatment, overlays, outro, and exports still work. The model and Python packages need an initial installation; inference and rendering then use local resources. For a real recording, check pauses during demos and music, and never blindly delete every flagged interval.

## Eight skills / Oito skills

| Skill | Implementation in v0.2 |
|---|---|
| Speech Intelligence | Local faster-whisper adapter; SRT repeat/filler/retake candidates; verified autocut dry-run adapter |
| Smart Cut | FFmpeg silence detection, interval validation and precise trim/concat; autocut and cutcli adapters |
| Cinematic Engine | Timed translucent text overlays (Pillow or drawtext) and existing animated outro |
| Audio Intelligence | Optional FFT denoise; single-pass loudness normalization |
| Brand Identity | Private reusable assets and example configuration |
| Subtitle Intelligence | Local SRT generation and timeline remapping |
| Social Media Engine | 16:9, 9:16, 1:1 fit/pad; 720/1080 settings |
| Export & Quality | H.264/AAC MP4, FFprobe metadata; FCPXML handoff; non-overwrite checks |

## Verified upstream integrations

The four independent mirrors in [UPSTREAMS](docs/UPSTREAMS.md) are pinned by commit in `smartedit/upstreams.json`. Smart Edit detects what is installed locally; it never installs, downloads a model, launches an editor, or calls a remote API on its own. No third-party source is vendored here.

| Provider | Verified locally | Unified tools |
|---|---|---|
| autocut | Real `--dry-run` with a supplied word-timings JSON, offline | `autocut_plan` |
| SilenceCutter | Local `cutcli` build generated a real FCPXML without opening Final Cut | `silencecutter_plan` |
| MakeMyClip | Real local MCP handshake, tools/list and read-only `timeline_show` under Node 24; not installed system-wide | `probe_integration` |
| WeftCut | Real local MCP handshake and down-state tools from a locally built `weftcut`; app not installed, so no project edits | `probe_integration` |

```bash
smartedit integrations                 # local availability and pinned commits
smartedit capabilities                 # eight-skill coverage map
SMARTEDIT_AUTOCUT_SRC=~/path/autocut \
  smartedit autocut-plan video.mp4 words.json --preset talk
SMARTEDIT_SILENCECUTTER_BIN=~/path/cutcli \
  smartedit silencecutter-plan video.mp4 edit.fcpxml --preset balanced
SMARTEDIT_WEFTCUT_MCP='/absolute/path/weftcut mcp' smartedit probe weftcut
```

Environment overrides: `SMARTEDIT_AUTOCUT_SRC`, `SMARTEDIT_AUTOCUT_BIN`, `SMARTEDIT_SILENCECUTTER_BIN`, `SMARTEDIT_MAKEMYCLIP_MCP`, `SMARTEDIT_WEFTCUT_MCP`. Integrations are optional; local editing works without them.

## MCP integration

This package implements twelve tools via the official MCP Python SDK v1 adapter or the built-in legacy stdio fallback: seven original local tools plus five integration tools (`integration_status`, `integration_capabilities`, `probe_integration`, `autocut_plan`, `silencecutter_plan`). The eight skills are workflow instructions, not eight separate servers. For clients that accept local stdio MCP, use the absolute installed executable and a dedicated workspace:

```json
{
  "mcpServers": {
    "sovereign-smart-edit": {
      "command": "/absolute/path/sovereign-smart-edit/.venv/bin/smartedit-mcp",
      "args": [],
      "env": {"SMARTEDIT_WORKSPACE": "/absolute/path/SmartEditWorkspace"}
    }
  }
}
```

Use client-specific configuration (Claude Code / Codex / OpenCode may differ). Plugin manifests and SKILL.md files are starter packaging; installation in each host has not been validated. ChatGPT Desktop local MCP eligibility depends on the current platform requirements; do not submit or register this prototype as an update to Web One. See [MCP guide](docs/MCP.md).

## Test / Quality

```bash
python -m unittest discover -s tests -v
```

Tests exercise actual FFmpeg rendering and silence detection with synthetic video/audio, SRT timing, paths, overwrite protection, the Pillow overlay fallback, the autocut dry-run adapter, a cutcli contract stub, manifest pinning and local MCP stdio probes, including a delayed-server regression. See [validation](docs/VALIDATION.md). v0.2 does not offer fully automatic semantic editing, AI 3D animation, automatic camera tracking, translation, a desktop GUI or production review approval. The local speech adapter and MCP host compatibility require further runtime verification. The official MCP SDK adapter was verified in a separate temporary venv and remains optional; the built-in stdio path is covered without it.

## License & privacy

MIT covers this original integration code, not FFmpeg, Whisper weights, other dependencies or channel assets. Dependencies have their own licenses. The core is designed to run locally without calling external APIs; MCP clients may send tool inputs/results to their own providers. Never expose the local file tools through an unauthenticated remote server. Originals are preserved; review generated edits before publishing.

## Independent source backups

See [upstream mirrors and publication](docs/UPSTREAMS.md). Run `python3 scripts/publish.py` to inspect the no-write plan. The four external integrations are independently mirrored, pinned and locally detected; full editing through MakeMyClip and WeftCut still requires their own local apps/runtimes.
