# Langflow Cloud

Connect Langflow's Atomic Memory components to Hosted Cloud. Cloud does not require Docker or a memory model-provider key.

## 1. Get a project key

In your Cloud test project, create a dedicated [API key](/cloud/how-to/api-keys) and save it in your secret manager. Already using the [CLI](/cli) with that project? You can run `am key create langflow` instead.

Switching from Local or a custom endpoint? [Clear old settings first](/cli/environment#switch-back-to-cloud).

Copy the one-time `amc_…` key. Store it in Langflow's secret field, not in an exported flow definition.

## 2. Install the components

In the Python environment that runs Langflow, [install the published Python package](/integrations/frameworks/langflow/local#2-install-the-python-package) and [create the component entry files](/integrations/frameworks/langflow/local#3-install-the-langflow-component-entry-files). Those two steps do not require Core.

## 3. Allow the Cloud API

Remote API URLs are blocked by default. Remove `ATOMICMEMORY_LANGFLOW_ALLOW_REMOTE` from the service configuration and any environment file first: it bypasses the allowlist. Allow only the Atomic Memory Cloud hostname when starting Langflow:

```bash
unset ATOMICMEMORY_LANGFLOW_ALLOW_REMOTE
export ATOMICMEMORY_LANGFLOW_ALLOWED_HOSTS=api.atomicstrata.ai
export LANGFLOW_COMPONENTS_PATH="${LANGFLOW_COMPONENTS_PATH:-$HOME/.langflow/components}"
langflow run
```

The allowlist checks hostnames, not protocols or ports, and still permits loopback. Use the exact HTTPS URL below. Restrict flow editing, execution, and secret binding to trusted operators. An editor can change memory scope or bind secrets to other components.

## 4. Configure each component

| Field | Value |
| --- | --- |
| Provider | `atomicmemory` |
| API URL | `https://api.atomicstrata.ai` |
| API Key | The one-time `amc_…` secret |
| User ID | A stable application user identity |
| Session ID | In **Store Message**, set this to the same value as **User ID**. |
| Scope to session | Leave off in **Search Context**. |

In plugin 0.1.17, open advanced settings to set **Session ID**. Store Message inherits the current flow session if **Session ID** is blank. Cloud treats that session as the memory subject instead of **User ID**. Setting both fields to the same per-user value makes the write and lookup use the same subject. Do not reuse that value across users. See [Scopes and identity](/sdk/concepts/scopes-and-identity).

## 5. Check recall

1.  Send `I prefer dark mode.` to **Store Message**. Check the created and updated counts. Its text output echoes the input even if nothing was saved.
2.  Run **Search Context** separately with **Use packaged context** off. Enter `What display mode do I prefer?` as **Query** and inspect **Context**. If empty, check the project key and both identity fields before retrying.

If you need distinct conversation IDs, use the [Python SDK](/sdk/python) with only `scope.user` for Cloud memory and keep conversation IDs in your app.

For component behavior and flow patterns, see [Langflow Local](/integrations/frameworks/langflow/local).

## Connected Local option

For self-hosted Langflow connected to local or private Core, use [Langflow Local](/integrations/frameworks/langflow/local).
