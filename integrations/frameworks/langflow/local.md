# Langflow Local

Add durable, cross-session memory to Langflow flows with Atomic Memory custom components.

## What you get

-   **Chat Memory.** Read-only LangChain message history backed by Atomic Memory list operations.
-   **Search Context.** Query-driven recall that can return packaged prompt context or search-only results.
-   **Store Message.** Explicit writes from a flow into durable memory.
-   **Delete Memories in Scope.** Confirm-gated cleanup for test data or user-requested erasure.
-   **SDK-backed integration.** Components call the Python `atomicmemory` SDK rather than hand-rolled HTTP.

Already ran am init --local?

`am init --local` uses OpenAI for both extraction and embeddings. If you want this guide's local `transformers` embeddings (embeddings are computed locally; no embedding API calls), keep running Core with the Docker command in step 1 below. Otherwise, skip step 1 and use your `CORE_API_KEY` from `am instance status --show-secrets` instead of `local-dev-key`.

## Quick start

### 1. Start Core

Start local core before starting Langflow. The default local endpoint is `http://127.0.0.1:17350`. Prefer [Open Source Quickstart](/open-source/quickstart) (`am init --local`) and the `CORE_API_KEY` from `am instance status --show-secrets`. The inline `docker run` below is a minimal local alternative that uses `local-dev-key`.

```bash
export OPENAI_API_KEY="sk-..."

docker run -d --pull always \
  --name atomicmemory-core \
  -p 127.0.0.1:17350:17350 \
  -e LLM_PROVIDER=openai \
  -e OPENAI_API_KEY=$OPENAI_API_KEY \
  -e EMBEDDING_PROVIDER=transformers \
  -e EMBEDDING_DIMENSIONS=384 \
  -v $HOME/.atomicstrata/atomicmemory-docker:/var/lib/atomicmemory/postgres \
  ghcr.io/atomicstrata/atomicmemory-core:latest
```

Important note

This quickstart uses the free local `transformers` embedding model so it can run without a separate embedding API key. For production or higher-recall use, switch core to a stronger paid embedding provider as soon as you are ready.

### 2. Install the Python package

Use the Python interpreter that runs Langflow, not a separate system Python. Choose a host-supported Python version at least 3.11.5 for patched Soup Sieve. Keep `soupsieve>=4.0.0`: plugin 0.1.17 does not enforce this security requirement.

**Existing Langflow host:** keep its interpreter and environment intact for rollback. If it runs Python older than 3.11.5, use the fresh setup below with a separate, supported Python 3.11.5 or newer. Otherwise, recreate the host in a disposable environment with the same Python version and the original lockfile or pinned deployment recipe. Don't copy a virtual environment directory: its launchers can point at the original interpreter.

Compare `python -m pip freeze --all` privately in both environments. Every package version, including pip, must match. The output can contain private URLs and doesn't identify every index or wheel. Verify sources, exact VCS revisions and artifact hashes against the original lockfile or deployment records. If any check fails or can't be verified, use the fresh setup below as a separate installation. Otherwise, preview the change in the disposable environment:

```bash
python -m pip check &&
python -m pip list &&
host=$(python -c 'from importlib.metadata import version; print(version("langflow"))') &&
  python -m pip install --dry-run "langflow==$host" "atomicmemory-langflow[langflow]==0.1.17" "soupsieve>=4.0.0"
```

Compare `Would install` with the installed versions. Stop on conflicts or unexpected version changes, including downgrades. A dry run can miss conflicts with other component packs. Fix a broken baseline first or use the fresh setup below. In the recreated environment, repeat the install without `--dry-run`, then run `python -m pip check` again. Discard the test environment if that check fails.

**Fresh virtual environment:** the command below can select a different Langflow version. Install Langflow and the components together:

```bash
python -m pip install "atomicmemory-langflow[langflow]==0.1.17" "soupsieve>=4.0.0"
python -m pip check
```

Before starting a test instance, give it its own configuration, components directory and database. A new virtual environment alone does not isolate those resources. Back up an existing database before any upgrade. After verifying the components in isolation, record the tested versions in your deployment recipe and redeploy with the intended service settings.

### 3. Install the Langflow component entry files

Create Langflow's four thin component entry files from the published Python package. For a custom location, first export `LANGFLOW_COMPONENTS_PATH` as one absolute directory you control. Use the same setting at startup.

```bash
python - <<'PY'
import os
from importlib import import_module
from importlib.metadata import version
from pathlib import Path

entries = {
    "chat_memory.py": ("chat_memory", "AtomicMemoryChatMemoryComponent", "AtomicMemoryChatMemory"),
    "search_context.py": ("search_context", "AtomicMemorySearchContextComponent", "AtomicMemorySearchContext"),
    "store_message.py": ("store_message", "AtomicMemoryStoreMessageComponent", "AtomicMemoryStoreMessage"),
    "delete.py": ("delete", "AtomicMemoryDeleteComponent", "AtomicMemoryDeleteMemories"),
}
if version("atomicmemory-langflow") != "0.1.17":
    raise SystemExit("Expected atomicmemory-langflow 0.1.17")
for module, base, _ in entries.values():
    getattr(import_module(f"atomicmemory_langflow.{module}"), base)
root = Path(os.environ.get("LANGFLOW_COMPONENTS_PATH") or Path.home() / ".langflow/components")
if not root.is_absolute():
    raise SystemExit("Use an absolute LANGFLOW_COMPONENTS_PATH")
target = root / "atomicmemory"
target.mkdir(parents=True, exist_ok=True)
for filename, (module, base, name) in entries.items():
    source = f"from atomicmemory_langflow.{module} import {base}\n\n\nclass {name}({base}):\n    pass\n"
    path = target / filename
    try:
        with path.open("x", encoding="utf-8") as entry:
            entry.write(source)
    except FileExistsError:
        if path.is_symlink() or not path.is_file() or path.read_text(encoding="utf-8") != source:
            raise SystemExit(f"Review the existing component before continuing: {path}")
        print(f"Verified existing component: {path}")
print(f"Atomic Memory component directory: {target}")
PY
```

The script creates missing files without overwriting existing components. If a file differs, back it up and compare it with the wrapper above before replacing it. Rerun the script before restarting Langflow. It uses the `atomicmemory/` category under the configured components root, defaulting to `$HOME/.langflow/components`.

### 4. Restart Langflow

Start or restart Langflow with the same components root:

```bash
LANGFLOW_COMPONENTS_PATH="${LANGFLOW_COMPONENTS_PATH:-$HOME/.langflow/components}" langflow run
```

The components appear in the Langflow sidebar under the **atomicmemory** category.

### 5. Configure the components

For local core:

| Field | Value |
| --- | --- |
| Provider | `atomicmemory` |
| API URL | `http://127.0.0.1:17350` |
| API Key | `local-dev-key` |
| User ID | A stable user id, for example `demo-user` |
| Session ID | Optional conversation or thread id |

Keep `User ID` stable across sessions when you want cross-session recall.

## Flow pattern

Use explicit write and explicit recall in the flow graph:

```text
Chat Input
  -> Store Message (AtomicMemory)
  -> Search Context (AtomicMemory)
  -> Prompt
  -> Model
  -> Chat Output
```

Run one session with a user fact:

```text
Remember that I prefer dark mode and I am allergic to peanuts.
```

Then run a new session with the same `User ID`:

```text
What should you keep in mind about me?
```

`Search Context` is user-scoped across sessions by default. Turn on its advanced `Scope to session` toggle only when retrieval should stay inside the current Langflow session.

## Component reference

### Chat Memory

Use **Chat Memory** when a Langflow component expects a message-history backend. It is read-only by design and does not auto-ingest every turn.

By default, Chat Memory fails closed if Open Source is unreachable. Turn on `Fail open on error` only for flows where an empty history is safer than stopping the run.

### Search Context

Use **Search Context** before a prompt or agent step. It retrieves relevant memory for the current input and can return either packaged prompt context or search-only results.

Packaged context requires a backend that supports Open Source's package extension. If packaging is unavailable, the component fails closed rather than silently degrading.

### Store Message

Use **Store Message** for deliberate writes. Store important user turns, assistant conclusions, research findings, or workflow state that should survive the current Langflow run.

Ingest runs extraction and embedding in core, so writes can take several seconds depending on the configured LLM and embedding providers.

### Delete Memories in Scope

Use **Delete Memories in Scope** for test cleanup or explicit erasure. It requires confirmation in the component configuration so accidental deletes do not run silently.

## Security notes

-   Put secrets only in the **API Key** field. Do not put API keys or bearer tokens in **Provider Config**, because flow JSON is easier to export and share.
-   `Provider Config` is allowlist-only for tuning keys such as `timeoutSeconds` and `apiVersion`.
-   The current integration accepts only the `atomicmemory` provider, even if a flow is modified through the API.
-   Remote API URLs are blocked by default. For private Core, set `ATOMICMEMORY_LANGFLOW_ALLOWED_HOSTS` to the exact Core hostname in the service environment. Set the component URL to the trusted HTTPS origin, including its port. The allowlist checks only the hostname and can still admit plaintext HTTP or a different port. Leave `ATOMICMEMORY_LANGFLOW_ALLOW_REMOTE` unset: enabling it allows any remote host, even with an allowlist.
-   Loopback remains accessible. Restrict flow editing, execution and secret binding to trusted operators and use network egress controls on shared deployments.
-   Retrieved memory is ordinary prompt context, not a system message.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| Components do not appear | Confirm `LANGFLOW_COMPONENTS_PATH` points at the parent of the `atomicmemory/` component directory, then restart Langflow. |
| Import error for `atomicmemory_langflow` | Follow the [pinned install in step 2](#2-install-the-python-package), including the Soup Sieve minimum, using the interpreter that runs Langflow. |
| Core connection fails | Confirm core is reachable at `http://127.0.0.1:17350` and the API key matches the core configuration. |
| Store creates no useful facts | Confirm core has a working LLM and embedding provider, then retry with a concrete factual message. |
| Search Context is empty | Confirm a prior Store Message wrote memories for the same `User ID`; use a query that references the stored context. |
| Cross-session recall does not work | Keep `User ID` the same and leave `Scope to session` off in Search Context. |
| Remote core URL is rejected | Set the operator-level remote-host allowlist environment variables before starting Langflow. |

## See also

-   [SDK Overview](/sdk/overview)
-   [Scope and identity](/sdk/concepts/scopes-and-identity)
