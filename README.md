# SOVEREIGN Smart Edit

**Offline-first video editing for AI agents.** | Edição audiovisual local, gratuita e não destrutiva.

Independent prototype v0.1.1 by Wesley S. Favarin. MIT integration code. No changes to SOVEREIGN Web One or its pending review. No mandatory paid API, account or watermark. Local processing needs FFmpeg and, optionally, a local speech model. Agent usage may still consume the agent provider's plan credits.

## Quick start / Instalação no Mac

```bash
brew install ffmpeg python@3.12
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[mcp,speech]'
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

| Skill | Implementation in v0.1 |
|---|---|
| Speech Intelligence | Local faster-whisper adapter; SRT repeat/filler/retake candidates for review |
| Smart Cut | FFmpeg silence detection, interval validation and precise trim/concat |
| Cinematic Engine | Timed translucent text overlays and existing animated outro |
| Audio Intelligence | Optional FFT denoise; single-pass loudness normalization |
| Brand Identity | Private reusable assets and example configuration |
| Subtitle Intelligence | Local SRT generation and timeline remapping |
| Social Media Engine | 16:9, 9:16, 1:1 fit/pad; 720/1080 settings |
| Export & Quality | H.264/AAC MP4, FFprobe metadata; non-overwrite checks |

## MCP integration

This package implements seven tools via the official MCP Python SDK v1 adapter or the built-in legacy stdio fallback. The eight skills are workflow instructions, not eight separate servers. For clients that accept local stdio MCP, use the absolute installed executable and a dedicated workspace:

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

Tests exercise actual FFmpeg rendering and silence detection with synthetic video/audio, SRT timing, paths, and overwrite protection. See [validation](docs/VALIDATION.md). v0.1 does not offer fully automatic semantic editing, AI 3D animation, automatic camera tracking, translation, a desktop GUI or production review approval. The local speech adapter and MCP host compatibility require further runtime verification. The built-in legacy stdio handshake, tool listing and doctor call passed subprocess tests. The official SDK could not be installed in the test environment.

## License & privacy

MIT covers this original integration code, not FFmpeg, Whisper weights, other dependencies or channel assets. Dependencies have their own licenses. The core is designed to run locally without calling external APIs; MCP clients may send tool inputs/results to their own providers. Never expose the local file tools through an unauthenticated remote server. Originals are preserved; review generated edits before publishing.

## Independent source backups

See [upstream mirrors and publication](docs/UPSTREAMS.md). Run `python3 scripts/publish.py` to inspect the no-write plan. The four external integrations are planned, not installed or tested.
