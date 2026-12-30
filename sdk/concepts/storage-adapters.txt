# Storage adapters

This page describes the SDK's client-side key/value storage adapters. It is not the artifact-storage API used for raw documents, S3, or Filecoin. For that server-backed artifact workflow, see [Artifact storage](/sdk/guides/artifact-storage).

The SDK's client-side storage subsystem is a thin, resilient abstraction over key-value storage. It is intended for applications that need persistent client-side state, for example, to pair with the `/embedding` and `/search` primitives in a no-backend topology.

Storage is a separate concern from the memory **backend**. The backend holds your memories; storage holds local data, caches, application state, queued writes, bundled knowledge bases. `MemoryClient` does not use `StorageManager` internally.

## The subsystem

Three parts matter:

-   **`StorageManager`**, the facade applications call. Handles validation, delegates to an adapter, runs the resilience stack.
-   **`StorageAdapter` interface**, the contract for data operations, lifecycle, availability, statistics and capabilities.
-   **Resilience layer**, retry, circuit breaker, health tracking, and corruption repair. These are on by default and can be tuned per deployment.

## Shipped adapters

The SDK exports two adapters out of the box:

| Adapter | When to use | Notes |
| --- | --- | --- |
| **`IndexedDBStorageAdapter`** | Browser, browser extension | Native IndexedDB. Do not assume stored values are encrypted. |
| **`MemoryStorageAdapter`** | Node.js, workers, tests | In-memory. Not persistent. Zero setup. |

```typescript
import {
  StorageManager,
  IndexedDBStorageAdapter,
} from '@atomicmemory/sdk/kv-cache';

const adapter = new IndexedDBStorageAdapter();
await adapter.initialize({ dbName: 'my-app-storage' });

const storage = new StorageManager([adapter]);
await storage.initialize();

await storage.set('preferences', { theme: 'dark' });
const prefs = await storage.get<{ theme: string }>('preferences');
```

## Chrome extensions and other targets

The SDK does **not** ship a `ChromeStorageAdapter`. Extension authors who want to back storage with `chrome.storage.local` implement the `StorageAdapter` interface themselves, the interface is small and the path is deliberate.

## Writing a custom adapter

Use the published interface to check your implementation. For example, a Chrome adapter needs the extension's `storage` permission and must limit `clear` to keys it owns.

```typescript
import type { StorageAdapter } from '@atomicmemory/sdk';
import { StorageManager } from '@atomicmemory/sdk/kv-cache';

async function openStorage(adapter: StorageAdapter) {
  const manager = new StorageManager([adapter]);
  await manager.initialize();
  return manager;
}
```

Implement `initialize`, `close`, `isAvailable`, `get`, `set`, `delete`, `has`, `keys`, `clear`, `batch`, `getStats` and `getCapabilities`. `delete` resolves to a boolean indicating whether the key existed. Reject unsupported batch operations instead of reporting success.

## Resilience: what is on by default

-   **Retry**, transient failures (quota, transaction aborts) are retried with exponential backoff.
-   **Circuit breaker**, sustained failures open the circuit; subsequent calls fail fast until the breaker half-opens and tests recovery.
-   **Health tracking**, the manager tracks adapter health and emits events on degradation.
-   **Repair**, detects corrupted entries in IndexedDB and attempts repair before falling back to an error.

All of this is opt-out, not opt-in. Applications that want stricter failure semantics can disable the resilience layer in favour of raw adapter calls.

## Next

-   [Embeddings](/sdk/concepts/embeddings), how to generate vectors locally
-   [Browser primitives](/sdk/guides/browser-primitives), composing storage with embeddings and search outside `MemoryClient`
