# Local MCP and release isolation

- Official SDK: https://github.com/modelcontextprotocol/python-sdk (v1 compatible adapter; pin `<2` deliberately).
- OpenAI desktop-only submission: https://developers.openai.com/plugins/deploy/desktop-only
- OpenAI review: https://developers.openai.com/plugins/deploy/app-review
- Packaging: https://developers.openai.com/plugins/build/plugins

`smartedit-mcp` runs a local stdio server. It prefers the optional official v1 SDK; if unavailable, it uses a built-in tested 2025-era handshake/tools protocol fallback. It exposes seven local tools plus five integration tools: `integration_status`, `integration_capabilities`, `probe_integration`, `autocut_plan` and `silencecutter_plan`. Status and capability calls never start an external process. `probe_integration` starts only a configured local MCP stdio command and performs initialize + tools/list; `autocut_plan` runs a dry run; `silencecutter_plan` writes a new FCPXML. Nothing installs, downloads a model, opens an editor, or calls a remote API. Use a dedicated workspace containing only the files you intend to edit. The server is not an HTTP deployment and should not be made publicly reachable. The caller must approve destructive editorial choices before rendering; the engine writes a new output only and does not delete media.

Use the client configuration syntax for the selected host, register the command, restart the MCP client if required, and verify `doctor` then `inspect_video` with a disposable sample. ChatGPT plugin registration, review, and desktop compatibility have not been tested. Keep Smart Edit in a separate GitHub repository and a separate plugin registration. Do not change the Web One submission.

OpenCode example (`opencode.json`, merge into existing configuration):

```json
{"mcp":{"sovereign-smart-edit":{"type":"local","command":["/absolute/path/.venv/bin/smartedit-mcp"],"environment":{"SMARTEDIT_WORKSPACE":"/absolute/path/SmartEditWorkspace"},"enabled":true}}}
```

Codex can use `codex mcp add sovereign-smart-edit -- /absolute/path/.venv/bin/smartedit-mcp` with the workspace environment set when the client starts. These examples are unvalidated in their respective clients.
