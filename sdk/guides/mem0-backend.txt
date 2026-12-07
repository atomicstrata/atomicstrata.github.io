# Using the Mem0 backend

`Mem0Provider` is the SDK's HTTP client for [Mem0](https://mem0.ai). It demonstrates the backend-agnostic design in practice: the same client, the same methods, a different engine behind the interface.

> **Support status.** Mem0 compatibility is available for core operations. Prefer `atomicmemory-core` when you need Open Source-specific capabilities such as packaging, temporal search, versioning, audit trails, lessons, and runtime config.

## Wire it up

```typescript
import { MemoryClient } from '@atomicmemory/sdk';

const memory = new MemoryClient({
  providers: {
    mem0: {
      apiUrl: 'http://localhost:8000',
      apiKey: process.env.MEM0_API_KEY,
      timeout: 30000,
    },
  },
});

await memory.initialize();
```

## Capability differences

`Mem0Provider` implements the six core operations (`ingest`, `search`, `get`, `delete`, `list`, `capabilities`) plus the `health` extension. It does **not** implement:

-   `package`, context packaging with token budgets
-   `temporal`, point-in-time search
-   `versioning`, per-memory history
-   `update`, in-place updates
-   `graph`, `forget`, `profile`, `reflect`, `batch`

Code that calls `memory.package()` on a Mem0-backed client will raise `UnsupportedOperationError`. Use the capability-probing pattern from [Capabilities](/sdk/concepts/capabilities) to handle this gracefully:

```typescript
const caps = memory.capabilities();

if (caps.extensions.package) {
  const pkg = await memory.package(request);
  injectContext(pkg.text);
} else {
  const page = await memory.search(request);
  injectContext(formatFallback(page.results));
}
```

## When to pick Mem0

-   You're already invested in Mem0's hosted platform or OSS deployment
-   You want to compare memory engines behind a single client
-   You're migrating from Mem0 and want a transition path without rewriting application code

For greenfield deployments where packaging, temporal queries, and versioning matter, `atomicmemory-core` is the supported first-class path.

## Next

-   [Swapping backends](/sdk/guides/swapping-backends), migrating memories between providers
-   [Migrate from Mem0 to Atomic Memory](/cloud/how-to/migrate-from-mem0), a tested script that copies Mem0 Platform memories into Atomic Memory
-   [Capabilities](/sdk/concepts/capabilities), the runtime contract that makes provider differences safe
