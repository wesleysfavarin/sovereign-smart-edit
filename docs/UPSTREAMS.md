# Independent upstream copies / Espelhos independentes

The four upstream projects declare MIT for their root source code. This does not automatically cover every asset, bundled binary, model, submodule, dependency, or trademark. Preserve all notices, original authors and history; audit nested licenses before public redistribution. Our own integration code is MIT. Do not imply the original authors endorse this project.

| Upstream | Independent destination (private) | Pinned commit | Planned role |
|---|---|---|---|
| https://github.com/MakeMyClip/editor | wesleysfavarin/smartedit-mirror-makemyclip | `a64efe20dab55a426213d4cc2e1a76776e10020f` | Transcript editing / MCP / timeline export |
| https://github.com/Sankew/SilenceCutter | wesleysfavarin/smartedit-mirror-silencecutter | `ecbf47333b9e31f472e27896043759b621bfb1b5` | macOS retakes and FCPXML |
| https://github.com/trsdn/autocut | wesleysfavarin/smartedit-mirror-autocut | `05d76a5328c166cc7fa5433b44d3a3392ce19dfa` | Optional local ASR / cut planning |
| https://github.com/WeftCut/WeftCut | wesleysfavarin/smartedit-mirror-weftcut | `240d7a1c83e707cda7b5908b59f50f629af8ef4b` | Timeline and effects MCP |

Root `LICENSE` text and SHA-256 were checked before publishing; the complete ref map is in `~/SmartEditBackups/publication-report.json`. The pinned commits above are the mirror `main` heads at verification time. SilenceCutter also publishes tag `v1.0` = `20bd9e5d1637a9425649943042512fce04a79d43`. Mirror Actions are disabled. No upstream writes, no force pushes, no automatic install scripts.

## Local verification (macOS Apple Silicon, 2026-12-12)

- **autocut**: real offline `--dry-run` from the pinned checkout using `PYTHONPATH=src` and a supplied word-timings JSON, producing `cut_plan.json`; no LLM, render or upload.
- **SilenceCutter**: `swift build -c release --product cutcli` succeeded with Swift 6.4.2 (WhisperKit 1.1.0 resolved from its package manifest), and a real `cutcli` run wrote a valid FCPXML. Smart Edit never passes `--open` or `--transcribe`.
- **MakeMyClip**: with a local Node 24 runtime, its pinned MCP server completed initialize + tools/list and a read-only `timeline_show` call that returned the empty `main` timeline. Nine tools were listed. The machine's default Node is 22.23.2, so it was run through a temporary `npx node@24` toolchain; full editing/export remains pending.
- **WeftCut**: the `weftcut` CLI was built from the pinned source with Go 1.27.5. Without the desktop app, its stdio shim completed the real MCP handshake and listed its two down-state tools (`weftcut_status`, `launch_weftcut`). Project editing/export requires the app, which is not installed, and Smart Edit never launches it.

No third-party source is copied into Smart Edit. `smartedit/upstreams.json` is the pinned registry; `smartedit/integrations.py` detects local commands and runs only bounded, explicit operations. No mirror or upstream SHA is claimed beyond the verified map above. A fork is not required. The public Smart Edit repository must remain independent of Web One. Never publish personal footage, brand assets, credentials, or model weights automatically.

## Publishing / publication

The GitHub CLI must be authenticated as wesleysfavarin. From the Smart Edit repository:

```sh
python3 scripts/publish.py              # print exact plan; no network or writes
python3 scripts/publish.py --execute   # create repos and push, no force
```

The script verifies the account, publishes only the current committed main branch of Smart Edit, clones each upstream bare, checks its root MIT text, saves a local Git bundle, creates a private independent destination, disables Actions there before pushing, then verifies the branch/tag hashes on GitHub. It refuses divergent existing mirrors. It preserves branch/tag history, not GitHub issues, release binaries, LFS content or submodule repositories; those require separately reviewed backups. Errors stop the run; already published copies are not rolled back. Authentication, DNS, network, repository creation and Actions permissions must work. No credentials should be pasted into chat. No changes to Web One.
