# The Dashboard

The **Dashboard** is the first thing you see when you open a project. It answers three questions at a glance: what is stored, how do I connect, and what happened recently. For a **Cloud** project it doubles as the activation path - get a key, wire up a tool, then confirm the traffic lands.

## What it does

-   Shows headline **stats** - stored memories and ingest, search, and package request counts - each with a tooltip defining exactly what it counts.
-   Provides **Connect your tools**: copy-ready snippets for Cursor, Claude Code, Claude Desktop, any MCP client, and the Node SDK, Python SDK, and CLI.
-   Lists the **most recent traces** with a link through to the full history.
-   Nudges you to **create an API key** first when a **Cloud** project has none.

## How it works

Each stat maps to a concrete API surface - for example, ingest requests count successful `POST /v1/ingest` calls - so the numbers are auditable, not estimates. For a **Cloud** project, create a dedicated key and set `ATOMICMEMORY_API_KEY` on your server. The [Node SDK](/sdk/quickstart) connects to the project automatically:

```ts
import { MemoryClient } from '@atomicmemory/sdk'

const memory = new MemoryClient()
await memory.initialize()
```

**Local projects** render a different overview: a live connection pill that pings your Core directly (not through the Cloud gateway), and the same tool snippets pointed at your local Core URL with your Core token / `CORE_API_KEY` instead of a Cloud API key. Connected Local sends a runtime heartbeat and operation traces to the console for visibility, but memory contents stay on your Core — so stats that would require reading memory content directly (like stored-memory counts) still show `n/a` placeholders.

## Key capabilities

-   **Defined metrics** - every stat's tooltip states the exact call it counts.
-   **One-paste integration** - connect a tool without leaving the page.
-   **Recent activity** - see the latest traces and jump to the full log.

## Related

-   [What is Memories](/cloud/how-to/what-is-memories)
-   [Understanding Traces](/cloud/how-to/traces)
-   [Managing API Keys](/cloud/how-to/api-keys)
-   [Usage & Limits](/cloud/how-to/usage)
