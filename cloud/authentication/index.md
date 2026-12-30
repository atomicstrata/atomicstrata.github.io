# Authentication

Atomic Memory and Core each authenticate requests differently. The console labels the two project types **Local** and **Cloud**; this page calls them **Connected Local** (Core running on your machine, connected to the console) and **Atomic Memory** (fully managed hosting) once, then uses the shorter **Local**/**Cloud** labels below. Use the right credential for the surface you're calling — mixing them returns `401`.

Callers

CLI / SDK / MCP / PlaygroundProject API key

Developer consoleSession JWT (browser OAuth)

Route classes

Memory API`/v1/*`

Dashboard API`/api/*`

user keys never forwarded

Engine

Open Source Core`AM_CORE_API_KEY` only

## Which credential do I need?

| I'm... | Use... | Get it from |
| --- | --- | --- |
| Running `am init` for the first time | Browser OAuth (PKCE) — handled automatically | The CLI opens your browser |
| Using `am memory *` after Hosted `am init` | Stored project API key (`amc_…`) — no export needed | Saved by `am init` in your profile |
| Calling the Cloud memory API (SDK, MCP, Playground) | A Cloud project API key (`amc_…`) | Console → **API Keys**, or `am init` for CLI |
| Making Local memory calls against your own Core | A Core token / `CORE_API_KEY` | Your local Core instance (`am init --local` wires this up) |
| Signed into the console in a browser | Your dashboard session — no key needed | Automatic after sign-in |

Two things trip people up:

-   A Cloud `amc_` key is **never** sent to Core as the memory bearer, and a Core token is **never** valid against the Cloud memory API. They are different credentials for different surfaces.
-   Local projects still have a Cloud key, but it's used only for **heartbeat and trace sync** back to the console — never for memory calls. `am init --local` and `am doctor --smoke` manage it for you; you don't copy or paste it.
-   Hosted Cloud profiles created by `am init` store the project API key locally. A stale `ATOMICMEMORY_API_KEY` in your shell is **ignored** for those init-managed profiles unless you set `ATOMICMEMORY_API_KEY_FORCE=1` for a one-off override. Hand-created Cloud profiles still honor explicit env exports.

## Init-managed Hosted Cloud keys

Plain `am init` (Hosted Cloud) provisions or reuses a per-installation API key named `am-cli-<12-hex>` and marks the profile `hosted_cloud_managed`. The CLI uses the stored `amc_` key for `am memory *` without requiring `export ATOMICMEMORY_API_KEY`.

| Profile type | `ATOMICMEMORY_API_KEY` in shell |
| --- | --- |
| Init-managed Hosted (`am init` default path) | Ignored — stored key wins |
| Hand-created Cloud profile | Honored when exported |
| One-off override | Set `ATOMICMEMORY_API_KEY_FORCE=1` |

Credentials live under the OS application support directory (macOS: `~/Library/Application Support/ai.atomicstrata.atomicmemory/`; Linux: `$XDG_CONFIG_HOME/atomicmemory/`). `~/.atomicmemory/env` is PATH activation only.

## Where do memory calls go?

Only **Cloud** memory routes go through the Cloud gateway. **Local** memory calls (ingest, search) go straight to your own Core — they never touch the Cloud gateway. Your local Core still reports a runtime heartbeat and redacted operation traces to the console. Core can send content to the model providers you configure for extraction and embedding.

| Project type | Memory calls (`ingest`, `search`) | Heartbeat + traces |
| --- | --- | --- |
| **Local** | Your own Core, direct — no Cloud gateway | Cloud, for console visibility |
| **Cloud** | Cloud gateway | Cloud |

## Cloud project API keys

Create and manage these in the console under **API Keys**. See [Managing API Keys](/cloud/how-to/api-keys) for the full create/rotate/revoke flow.

```text
Authorization: Bearer amc_dev_xxxxxxxxxxxxxxxx
```

Properties:

-   Returned **exactly once** at creation; only a masked prefix is shown after
-   Scoped to a single Cloud project
-   Verified on every Cloud memory API request

Example:

```bash
curl -X POST https://api.atomicstrata.ai/v1/memories/search/fast \
  -H "Authorization: Bearer $ATOMICMEMORY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"user_id": "default", "query": "seat preference", "limit": 5}'
```

### SDK and MCP

Supply `ATOMICMEMORY_API_KEY` from your secret manager to the Node SDK or stdio MCP server. Both select Cloud with a project key. See [environment variables](/cli/environment) for Local and custom servers.

MCP tools (`memory_ingest`, `memory_search`, `memory_list`, `memory_package`) hit the same `/v1/memories/*` routes through this gateway.

### Playground

The Playground routes to the credential for the project's type: a **Cloud** project's Playground posts to the Cloud API with the Cloud project API key you paste in; a **Local** project's Playground calls your Core directly with your Local Core token instead, never through the Cloud gateway. Either way, the credential stays in browser memory only for that session — it is never stored or embedded in client bundles. See [Using the Playground](/cloud/how-to/playground) for the full walkthrough.

## Local: Core token or CORE_API_KEY

Local memory calls authenticate directly against your own Core, not the Cloud gateway. `am init --local` starts Core with a token already configured, so you rarely need to set this by hand — find it with:

```bash
am instance status --show-secrets
```

That prints the `CORE_API_KEY` `am init --local` generated for your Core. Point any SDK, MCP client, or curl call at your Core's URL (`http://127.0.0.1:17350` by default) with that token — not your Cloud `amc_` key.

Run `--show-secrets` only in a private terminal. Store the value in a secret manager. To load it in Bash without saving it in shell history:

```bash
unset CORE_API_KEY
printf 'Core API key: '; IFS= read -rs CORE_API_KEY && test "${#CORE_API_KEY}" -gt 0 && export CORE_API_KEY && printf '\n'
```

If you run Core yourself outside `am init --local`, set an explicit `CORE_API_KEY` on the process and use that same value in clients.

## Dashboard session

Console routes require a signed-in session. You never handle this credential directly — sign in at [memory.atomicstrata.ai/signup](https://memory.atomicstrata.ai/signup) or [memory.atomicstrata.ai/login](https://memory.atomicstrata.ai/login) and the console manages the session for you, including for the Playground UI shell around a pasted Cloud key.

## CLI auth modes

The [Atomic Memory CLI](/cli) supports two flows:

| Command | Auth | Purpose |
| --- | --- | --- |
| `am init` / `am auth login` | Browser OAuth (PKCE) | Sign-in, project connection, dashboard commands |
| Stored profile key | Saved `amc_` key (init-managed Hosted) | `am memory ingest` / `search` after Hosted `am init` |
| `ATOMICMEMORY_API_KEY` env | Cloud project API key | SDK, MCP, Playground, or hand-created profiles |
| `ATOMICMEMORY_API_KEY_FORCE=1` | Forces env key over init-managed profile | One-off override |

`am memory ingest`/`search` against a Hosted Cloud project after `am init` use the stored key — no export required. Against a Local project (`am init --local`), the same commands use your local Core directly and need neither Cloud credential set manually.

## Security reporting

Report vulnerabilities per the [Atomic Memory Cloud API SECURITY policy](https://github.com/atomicstrata/am-cloud-api/blob/main/SECURITY.md).

## Advanced deployment details

The rest of this page is for operators running or customizing a deployment, not for evaluating or day-to-day use.

### JWT audience (non-local deploys)

Configure your identity provider's session JWT template with:

```json
{
  "aud": "atomicmemory-cloud"
}
```

The `aud` claim must match `JWT_AUDIENCE` on the cloud API.

### Browser proxy pattern

The developer console **never** calls the cloud API directly from the browser for dashboard operations. Next.js Route Handlers obtain the session token server-side and forward the JWT to `AM_API_URL`, which the browser bundle never sees directly.

This keeps CORS strict — set `CORS_ALLOWED_ORIGINS` on the API to the console origin only (`https://memory.atomicstrata.ai`).

### Cloud → Core infrastructure credential

For Cloud projects, the cloud gateway never forwards a user's API key to Open Source Core. Outbound calls from the gateway to the managed Core fleet use a separate infrastructure credential (`AM_CORE_API_KEY`), set by the operator — it is not a credential end users ever see or configure.

## Related docs

-   [Open Source Quickstart](/open-source/quickstart) — Connected Local via `am init --local`
-   [Quickstart](/quickstart) — create a project and your first memory
-   [Developer Console](/cloud/console) — dashboard tour
-   [Managing API Keys](/cloud/how-to/api-keys) — create, rotate, revoke
-   [The Dashboard](/cloud/how-to/dashboard) - project landing page and activation path
