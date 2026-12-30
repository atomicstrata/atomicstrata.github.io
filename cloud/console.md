# Developer Console

The Atomic Memory developer console at **[memory.atomicstrata.ai](https://memory.atomicstrata.ai)** is a Next.js dashboard for provisioning projects, managing API keys, exploring memories, and inspecting AUDN mutation traces.

All `/app/*` routes require sign-in. The marketing landing page and `/share/*` public memory viewer stay open without an account.

## First-run onboarding

[Sign up](https://memory.atomicstrata.ai/signup), select or create an organization, then choose where to store your memories:

-   **Hosted Cloud:** Follow the [Quickstart](/quickstart) and run `am init`. Open your Cloud project to verify your first memory.
-   **Connected Local:** Follow the [Open Source Quickstart](/open-source/quickstart) and run `am init --local` on the machine running Docker. Once Core reports **Online**, open your Local project's **Overview**.

See [Plans & Billing](/cloud/how-to/billing) for project allowances.

## Inside a project

Each project includes:

| Section | Purpose |
| --- | --- |
| **Overview** | Stats, integration snippets, setup checklist |
| **Memories** | Memory Explorer with filters, inline evidence, trace deep-links |
| **Traces** | AUDN mutation and retrieval trace viewer, updates live |
| **API Keys** | Create, list, and revoke project keys |
| **Usage** | Usage events and stored memory counts |
| **Playground** | Interactive ingest and search (Atomic Memory key or Connected Local Core) |
| **Settings** | Project configuration |
| **Audit** | Project-scoped admin audit log |

Memory and trace views update live as new activity happens — no manual refresh needed. Session and proxy details behind that live update behavior are covered in [Authentication → Advanced deployment details](/cloud/authentication#advanced-deployment-details), not repeated here.

## Setup checklist

The sidebar **SetupGuide** tracks activation milestones:

-   First API key created (Atomic Memory projects only)
-   First ingest completed
-   First search completed

Complete these from the Overview page or Playground.

## Integration snippets

The project Overview surfaces copy-paste snippets for:

-   MCP (`@atomicmemory/mcp`)
-   TypeScript and Python SDKs
-   Claude Code plugin
-   Atomic Memory CLI (`am memory ingest`)

Snippets use your project's API base URL automatically for Atomic Memory projects.

## Public memory sharing

`/share/*` renders a read-only memory list for unauthenticated visitors. Sign-in CTAs appear in the chrome for visitors who want full console access.

## Related docs

-   [Authentication](/cloud/authentication) - how the console authenticates to the API
-   [The Dashboard](/cloud/how-to/dashboard) - project landing page and activation path
-   [Platform Observability](/platform/observability) - trace schema on the engine side
