# CLI reference

New to `am`? [Save your first memory](/cli). For a specific command, see the [command tables](#common-commands) or run `am <command> --help`.

## Atomic Memory CLI (am)

The **Atomic Memory CLI** (**`am`**) is the primary CLI for Hosted Cloud and Connected Local: browser login, project management, API keys, memory commands, and diagnostics. For Hosted Cloud on 0.5.0, [configure MCP manually](#agent-host-mcp-manual-install) even if the init success message suggests `am integrate`.

Install from `get.atomicstrata.ai`. Defaults to `https://api.atomicstrata.ai`.

### Install

Switching from Local or a custom endpoint? [Clear old settings first](/cli/environment#switch-back-to-cloud).

For Hosted Cloud, install and run `am init` in one step:

```bash
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh -s -- --init
source "$HOME/.atomicmemory/env"
```

Install only, then choose a backend:

```bash
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh
source "$HOME/.atomicmemory/env"
```

Run `am init` for Hosted Cloud or `am init --local` for Connected Local. These examples use `am` 0.5.0. Check `am --version` and `am init --help`. If `--cloud` or `--local` is missing, rerun the installer and check `command -v am` for an older binary on your PATH.

Prebuilt binaries support macOS and glibc Linux (x86\_64 and arm64). The installer writes the `am` binary to the first suitable writable directory on PATH among `~/.local/bin`, `/opt/homebrew/bin` and `/usr/local/bin`, falling back to `~/.local/bin`. PATH activation lives in `~/.atomicmemory/env`. Credentials are stored separately (see [Defaults](#defaults) below).

Pin a version (for example, `0.5.0`):

```bash
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh -s -- --version 0.5.0
```

Skip PATH modification:

```bash
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh -s -- --no-modify-path
```

Do I need `am init` after install?

For a fresh interactive setup, run `am init` once. The `--init` installer already does this and requires an interactive terminal. Updating the binary keeps existing profiles. For Cloud memory commands you can also supply a [project key](/cloud/authentication#cli-auth-modes) directly.

Pick a path in the next two sections:

1.  **[Hosted Cloud (default)](#hosted-cloud-am-init-default)** — plain `am init`
2.  **[Connected Local](#connected-local-am-init---local-opt-in)** — `am init --local` (opt-in; not the default after a fresh cloud-first install)

### Hosted Cloud: am init (default)

Plain `am init` defaults to **Hosted Cloud**: managed memory with no Docker or OpenAI key. The CLI signs you in, selects a Cloud project, provisions or reuses a per-installation API key (`am-cli-<12-hex>`), saves the active profile, and leaves you ready to run memory commands.

```bash
am init
am --scope-user user_001 memory ingest "I prefer aisle seats when flying."
am --scope-user user_001 memory search "seat preference"
```

Interactive `am init` offers:

1.  **Hosted Cloud** (default): managed memory, no Docker
2.  **Connected Local**: Core on this machine (`am init --local`)

Use a private test project for `user_001`. In a shared project replace it with a stable, unique ID. Use the same ID in your agent configuration.

On a remote terminal, use `am init --device` and follow the sign-in instructions on another device. For automation after login, specify the project. Its type selects the backend, so confirm it's a Cloud project first.

```bash
am init --yes --project "<cloud-project-id>"
```

With zero Cloud projects and `--yes` (or no TTY), init prints the onboarding URL and recovery command and exits nonzero. Complete onboarding in the browser, then run `am init` again.

Full SDK walkthrough: [Quickstart](/quickstart). Something not working? See [Troubleshooting](/cloud/troubleshooting).

### Connected Local: am init --local (opt-in)

Connected Local is the **second** init path, not the default after install. Use it when you want Core on this machine with console visibility. Core runs in Docker. For the OpenAI provider, enter the key at the hidden prompt to save it, or supply `OPENAI_API_KEY` from a secret manager for this run.

```bash
am init --local
```

On Apple Silicon Macs, you can instead run the Metal SLM on the host. Core still needs Docker, but this path needs no OpenAI key (`am` 0.4.0+):

```bash
am init --local --slm
```

Full walkthrough: [Open Source Quickstart](/open-source/quickstart). Re-check anytime with `am doctor --smoke`.

Already created a Local project in the console? Run `am init --local --project <slug>` instead.

### Instance status

Check what `am init --local` connected and configured:

```bash
am instance status
```

In a private terminal only, `am instance status --show-secrets` prints the `CORE_API_KEY` `am init --local` configured for your Core — see [Authentication → Local: Core token or `CORE_API_KEY`](/cloud/authentication#local-core-token-or-core_api_key).

### Migration

Move one user's memories from Local to Cloud on Basic or higher. Start with the Connected Local profile selected. Follow the [migration walkthrough](/cloud/how-to/migrate) to create a private export, verify the identities and import into the intended Cloud project.

Export uses the linked identity or, without one, `default`. To export another user with a Core key, add `--user-id "<user-id>"`. The global `--scope-user` doesn't select the export user. A Connected Local JWT requires its bound ID. Check the record count and user IDs before importing. If a Local record has a session ID, 0.5.0 exports it as `scope.user`. Cloud import uses that value ahead of `user_id`. Stop if it would place data under the wrong user.

**Export** requires an **active Connected Local profile**. Switch with `am config profile use <local-profile>` before exporting (see [Switch Hosted Cloud and Connected Local](/cloud/faq/switch-cli-profiles)). Export fails without mutating your profile if the active profile is Hosted Cloud.

**Import** sends records in chunks of 500 per request. v1 supports `--mode merge` only (the default). Imported memories merge with existing scope data. The Cloud API rejects `--mode replace-scope`. Check the `failed` count even when the command exits successfully.

Memory-only — trace history doesn't move. Full walkthrough: [Migrate to Atomic Memory](/cloud/how-to/migrate).

### Agent host MCP: manual install

For Hosted Cloud with `am` 0.5.0, follow your [agent's MCP guide](/integrations/mcp) to configure the server manually. If you already ran `am integrate`, [check the existing configuration](#repair-cloud-mcp).

`am init` saves a per-install CLI key for `am memory *`, but it does **not** print that secret. Follow the [host guide](/integrations/overview#coding-agents) to install the server and create a dedicated key. If you already created one for this host, reuse it. Otherwise, create one on the project's [API Keys](/cloud/how-to/api-keys) page.

Alternatively, run this in a private terminal with logging disabled. In 0.5.0 the secret appears on stderr even with `--quiet`, and in the default and JSON output on stdout. Keep both streams out of logs.

```bash
am key create mcp
```

Save the one-time secret in a secret manager and have it set `ATOMICMEMORY_API_KEY` for the host process. Keep a stable per-person user ID and scope lock in your personal MCP configuration.

Use the [hidden prompt](/cli#load-a-host-key-in-bash-or-zsh) for a temporary session.

#### Repair Cloud MCP

Check `am --version`. On 0.5.0, `am integrate` uses `USER`, then `USERNAME`, then `default` if neither is set, ignoring both `--scope-user` and `ATOMICMEMORY_SCOPE_USER`. Two people in the same project can end up using the same ID. The generated entry also puts the project ID in the namespace filter for searches. Ingest doesn't set that namespace, so searches can miss newly saved memories. `am integrate doctor` compares against the generated configuration and can't verify recall.

1.  Open the existing `atomicmemory` entry in your [agent's configuration](/integrations/mcp). Note the current `ATOMICMEMORY_SCOPE_USER` before replacing the entry with the manual configuration for your host. Keep only one entry.
2.  Set `ATOMICMEMORY_SCOPE_USER` to a stable ID unique to you in this project and `ATOMICMEMORY_SCOPE_LOCK=true`. Reuse the old ID only if it was yours alone. Changing IDs leaves existing memories under the old ID.
3.  Remove `ATOMICMEMORY_SCOPE_NAMESPACE`, `ATOMICMEMORY_SCOPE_AGENT` and `ATOMICMEMORY_SCOPE_THREAD` from both the entry and the environment that launches your agent.
4.  Check for separately installed Atomic Memory hooks. Disable any hook unless you can confirm it uses the same user ID and project without namespace, agent, thread or workspace filters. Editing the MCP entry does not update hooks. Restart the agent.
5.  [Save and recall a test preference](/integrations/mcp#2-save-a-preference) in separate chats. For CLI searches, put `--scope-user` before `memory` and use the same ID as the agent.

On 0.5.0, rerunning `am integrate` can restore the old settings. The scope lock limits this server's tool calls. Use separate projects if people with project keys must not be able to read each other's memories.

### Diagnostics

| Command | What it checks |
| --- | --- |
| `am doctor` | Auth preflight, connect wiring (skipped for Hosted Cloud profile), optional `--smoke` |
| `am doctor --smoke` | End-to-end ingest → search → delete (Connected Local pipeline) |
| `am auth doctor` | OAuth endpoints and API reachability |
| `am connect doctor` | Local profile, login, Cloud sync key, Core health |
| `am integrate doctor` | MCP host config vs active profile |

```bash
am doctor
am doctor --smoke          # Connected Local round-trip
am auth doctor
am connect doctor          # Local only
am integrate doctor
```

### Dashboard commands (OAuth)

```bash
am auth login
am overview
```

Uses PKCE + browser — no config file required. The public OAuth `client_id` is baked into the binary.

### Memory commands

After `am init` (Hosted Cloud), the CLI stores your project API key. You do not need to export `ATOMICMEMORY_API_KEY` for normal use:

```bash
am --scope-user user_001 memory ingest "I prefer aisle seats when flying."
am --scope-user user_001 memory search "seat preference"
am --scope-user user_001 memory list
```

An init-managed Cloud profile prefers the saved key bound to its endpoint and project. If no matching key is available, it can use an exported `ATOMICMEMORY_API_KEY`. Clear old keys before switching endpoints. Use `ATOMICMEMORY_API_KEY_FORCE=1` only for an intentional override. For hand-created Cloud profiles or SDK/MCP clients outside the CLI, load `ATOMICMEMORY_API_KEY` using a secret manager or the [hidden prompt](/cli#load-a-host-key-in-bash-or-zsh).

See [Memory commands](/cli/memory) for file input, JSON output, automation and safe cleanup. See [Authentication](/cloud/authentication) for credentials.

### Defaults

| Setting | Default |
| --- | --- |
| API URL | `https://api.atomicstrata.ai` |
| Default profile | `cloud` (Hosted Cloud after plain `am init`) |
| OAuth callback | `http://127.0.0.1:9876/callback` |

Use the profile name from `am config profile list`. In the saved profile, `hosted-cloud-<project-id>` is a credential reference. Passing it as a profile name can select an unconfigured profile.

Config and credentials live under the OS application support directory:

-   macOS: `~/Library/Application Support/ai.atomicstrata.atomicmemory/`
-   Linux: `$XDG_CONFIG_HOME/atomicmemory/` (default `~/.config/atomicmemory/`)

`~/.atomicmemory/env` is PATH activation only — not where API keys are stored.

See [environment variables](/cli/environment) for endpoint and credential overrides. Use `am --profile <name>` or `ATOMICMEMORY_PROFILE` for one command, or `am config profile use` to change the saved default. See [Switch Hosted Cloud and Connected Local](/cloud/faq/switch-cli-profiles).

### Common commands

Grouped by job — each group links back to the section above.

#### Init & doctor

| Command | Description |
| --- | --- |
| `am init` | Hosted Cloud activation (default) |
| `am init --local` | Connected Local (Docker + OpenAI, or Docker + `--slm` on Apple Silicon Macs) |
| `am init --project <id-or-slug>` | Connect to an existing console project |
| `am doctor` | Auth + wiring checks for the active profile |
| `am doctor --smoke` | End-to-end memory round-trip (Connected Local) |
| `am integrate doctor` | MCP host config vs active profile |

#### Connect & instance

| Command | Description |
| --- | --- |
| `am auth login` | Browser OAuth login for dashboard commands |
| `am instance status` | Show what `am init --local` connected |
| `am instance status --show-secrets` | Same, including the local `CORE_API_KEY` |

#### Memory

| Command | Description |
| --- | --- |
| `am memory ingest <text>` | Ingest a memory claim |
| `am memory ingest --file ./note.txt` | Read one input from a file |
| `am memory search <query>` | Search memories |
| `am memory list` | List stored memories |
| `am memory get <id>` | Inspect one record |
| `am memory package <query> --token-budget 1200` | Prepare context for a prompt |
| `am memory delete <id>` | Delete the selected record immediately |

#### Migration commands

| Command | Description |
| --- | --- |
| `am migrate export --project <slug>` | Export one Local user's memories |
| `am migrate import --file <path> --target-project <slug>` | Import exported memories into a Cloud project |

#### Cloud administration

| Command | Description |
| --- | --- |
| `am overview` | Dashboard overview via your browser session |
| `am org list` | List organizations |
| `am project list` | List projects |
| `am key create <name>` | Create a Cloud API key; prints a one-time `amc_…` secret |

### Uninstall

```bash
curl --proto '=https' --tlsv1.2 -fsSL https://get.atomicstrata.ai/install.sh | sh -s -- --uninstall
```

Removes binaries and PATH blocks. Config and credentials in the application support directory are left intact unless you purge them manually.

### Related docs

-   [Quickstart](/quickstart) — Hosted Cloud first memory loop
-   [Open Source Quickstart](/open-source/quickstart) — Connected Local via `am init --local`
-   [Switch Hosted Cloud and Connected Local](/cloud/faq/switch-cli-profiles) — keep both profiles; switch default vs one-off
-   [Migrate to Atomic Memory](/cloud/how-to/migrate) — move memories with `am migrate`
-   [Troubleshooting](/cloud/troubleshooting) — recover from a failed init or doctor run
-   [Authentication](/cloud/authentication) — API key vs OAuth
-   [npm CLI (deprecated)](#core-cli-atomicmemorycli) — `import --type llmwiki` and Ink TUI only

---

## Core CLI (@atomicmemory/cli)

Deprecated: use `am`

The legacy Node.js `@atomicmemory/cli` (`atomicmemory`) is deprecated and no longer documented here. Use the [Atomic Memory CLI (`am`)](#atomic-memory-cli-am) for sign-in, `am init` and memory commands. For Cloud agents, use [manual MCP setup](/integrations/mcp).

The npm package stays published only for two leftover paths:

-   `atomicmemory import --type llmwiki` for importing an LLM wiki.
-   The Ink terminal UI (run `atomicmemory` in a TTY) for existing power users.
