# Independent upstream copies / Espelhos independentes

The four upstream projects declare MIT for their root source code. This does not automatically cover every asset, bundled binary, model, submodule, dependency, or trademark. Preserve all notices, original authors and history; audit nested licenses before public redistribution. Our own integration code is MIT. Do not imply the original authors endorse this project.

| Upstream | Independent destination (private initially) | Planned role |
|---|---|---|
| https://github.com/MakeMyClip/editor | wesleysfavarin/smartedit-mirror-makemyclip | Transcript editing / MCP / timeline export |
| https://github.com/Sankew/SilenceCutter | wesleysfavarin/smartedit-mirror-silencecutter | macOS retakes and FCPXML |
| https://github.com/trsdn/autocut | wesleysfavarin/smartedit-mirror-autocut | Optional local ASR / cut planning |
| https://github.com/WeftCut/WeftCut | wesleysfavarin/smartedit-mirror-weftcut | Timeline and effects MCP |

Status: sources identified and root license claims verified from upstream GitHub pages. No third-party source has been copied into Smart Edit; these adapters are not implemented yet. No mirror or upstream SHA is claimed until remote verification succeeds. A fork is not required. The public Smart Edit repository must remain independent of Web One. Never publish personal footage, brand assets, credentials, or model weights automatically.

On the Mac, install GitHub CLI, authenticate as wesleysfavarin, then from the Smart Edit repository run:

```sh
python3 scripts/publish.py              # print exact plan; no network or writes
python3 scripts/publish.py --execute   # create repos and push, no force
```

The script verifies the account, publishes only the current committed main branch of Smart Edit, clones each upstream bare, checks its root MIT text, saves a local Git bundle, creates a private independent destination, disables Actions there before pushing, then verifies the branch/tag hashes on GitHub. It refuses divergent existing mirrors. It preserves branch/tag history, not GitHub issues, release binaries, LFS content or submodule repositories; those require separately reviewed backups. `~/SmartEditBackups/publication-report.json` records verified hashes. Errors stop the run; already published copies are not rolled back. Authentication, DNS, network, repository creation and Actions permissions must work. No credentials should be pasted into chat. No changes to Web One.

Future integration: test each tool at a pinned mirror commit, audit runtime dependencies and optional network usage, then expose only verified operations through the unified local plugin. Do not execute upstream install scripts automatically.
