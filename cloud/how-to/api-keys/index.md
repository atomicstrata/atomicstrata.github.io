# Managing API Keys

Cloud and Local projects each have an **API Keys** page. A Cloud project key authenticates memory requests. A Local project's Cloud key connects Core to the console. Check which credential you have before you rotate or revoke it.

## Three credentials, three jobs

| Credential | Project type | Used for | Managed here? |
| --- | --- | --- | --- |
| Atomic Memory API key (`amc_…`) | Cloud | Memory API calls (ingest, search) from anywhere | Yes — on the Cloud project's API Keys page |
| Local project's Cloud key | Local | Heartbeat and trace sync back to the console — never memory calls | Yes — on the Local project's API Keys page |
| Core token / `CORE_API_KEY` | Local | Memory calls (ingest, search) against your own Core | No — lives in your Core environment |

`am init` can also issue a project key during setup. See [Authentication](/cloud/authentication#which-credential-do-i-need) for the full decision guide across all three.

## What it does

-   Creates an Atomic Memory key from a **name**.
-   Reveals each new secret **exactly once**, then retains only its masked prefix.
-   Lists every key with its status, prefix, creation time, and last use.

## Workspace API key limits

Your plan limits the number of **active API keys across all projects in the workspace**. Cloud project keys and Local projects' Cloud keys count toward the same limit. Core tokens do not count. The API Keys page shows one project's keys, including revoked keys, which do not count toward the limit.

| Plan | Default active API keys per workspace |
| --- | --- |
| Open Source, Basic, Pro, Max, Founding Developer (legacy) | 5 |
| Scale | 10 |
| Enterprise | No enforced cap |

If your workspace has a Cloud project, open **Settings → Usage** in that project and find **API keys** under **Plan limits**. For any workspace, including Local-only workspaces, `GET /api/billing/entitlements` on the Dashboard API returns the count in `usage.api_keys` and the limit in `limits.max_api_keys`. Project API keys cannot authenticate to this endpoint. After signing into the workspace with `am auth login`, use the CLI's login token without displaying it:

```bash
am auth token --print-token \
  | sed 's/^/Authorization: Bearer /' \
  | curl --fail --silent --show-error --header @- \
      https://api.atomicstrata.ai/api/billing/entitlements
```

When the workspace is at its limit, the **Create API key** dialog cannot create a key. Check the **API Keys** page in each project for unused keys. Revoke unused keys until the workspace is below the limit, then create the new key. For a higher limit, see [Plans & Billing](/cloud/how-to/billing). The key limit does not reset monthly. If `am init` reports this limit, see [CLI quota recovery](/cloud/troubleshooting#api-key-quota-full-during-am-init).

The Dashboard API's `POST /api/projects/{project_id}/api-keys` returns HTTP `429` with `error.code` set to `quota_exceeded` and `error.dimension` set to `max_api_keys`. Check both fields to distinguish the key limit from request rate limiting. Waiting or retrying does not free a slot.

## How it works

The full secret is shown a single time in a reveal banner the moment a key is created or rotated — copy it then, because it is never displayed again. For a **Cloud project**, your application supplies the key alongside the Cloud memory API URL:

```bash
export ATOMICMEMORY_API_KEY="<paste-your-secret>"
export ATOMICMEMORY_API_URL="https://api.atomicstrata.ai"
```

For a **Local project**, use [your Core token](/cloud/authentication#which-credential-do-i-need) for memory requests to your Core instance.

**Rotating** a key issues a fresh secret and revokes the old one in the same step; the replacement records which key it superseded (`rotated from`), so the lineage stays auditable. **Revoking** permanently disables a key. Both actions invalidate a live credential, so each asks for inline confirmation before it fires - a misclick must not silently break a production integration.

warning

A secret is shown only at creation or rotation and never again. If you lose it, rotate the key to mint a new one - the original cannot be recovered.

## Key capabilities

-   **One-time secrets** - the plaintext key is revealed once; only the prefix is stored afterward.
-   **Rotate in place** - swap the secret while preserving the key's identity and its rotated-from history.
-   **Atomic Memory only** — Local projects authenticate memory calls against your own Core with a Core token / `CORE_API_KEY`, not a key from this page.

## Related

-   [Authentication](/cloud/authentication) - which credential goes where
-   [The Dashboard](/cloud/how-to/dashboard)
-   [Usage & Limits](/cloud/how-to/usage)
-   [Reading the Audit Log](/cloud/how-to/audit-log)
